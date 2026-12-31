"""Synthetic insurance claims event processing with custom hash tables."""

from __future__ import annotations

import argparse
import csv
import random
from collections import Counter, OrderedDict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Generic, TypeVar

V = TypeVar("V")
_EMPTY = object()
_DELETED = object()


def stable_hash(key: str) -> int:
    """Deterministic 64-bit FNV-1a over UTF-8; not cryptographic."""
    value = 14695981039346656037
    for byte in key.encode("utf-8"):
        value = ((value ^ byte) * 1099511628211) & ((1 << 64) - 1)
    return value


def _prime(n: int) -> int:
    while True:
        if n >= 3 and all(n % i for i in range(2, int(n**0.5) + 1)):
            return n
        n += 1


class ChainedHash(Generic[V]):
    """Separate chaining with automatic resizing."""

    def __init__(self, size: int = 11) -> None:
        self.buckets: list[list[tuple[str, V]]] = [[] for _ in range(_prime(size))]
        self.count = 0

    def get(self, key: str, default=None):
        for k, value in self.buckets[stable_hash(key) % len(self.buckets)]:
            if k == key:
                return value
        return default

    @property
    def load_factor(self) -> float:
        return self.count / len(self.buckets)

    def put(self, key: str, value: V) -> None:
        bucket = self.buckets[stable_hash(key) % len(self.buckets)]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self.count += 1
        if self.load_factor > 0.75:
            buckets = self.buckets
            self.buckets = [[] for _ in range(_prime(len(buckets) * 2))]
            self.count = 0
            for b in buckets:
                for k, v in b:
                    self.put(k, v)


class OpenHash(Generic[V]):
    """Open addressing with prime capacities; <= .45 occupancy for quadratic probing."""

    def __init__(self, strategy: str = "linear", size: int = 11) -> None:
        if strategy not in {"linear", "quadratic", "double"}:
            raise ValueError("invalid strategy")
        self.strategy = strategy
        self.slots: list = [_EMPTY] * _prime(size)
        self.count = self.used = 0

    @property
    def load_factor(self):
        return self.count / len(self.slots)

    def _indices(self, key: str):
        n = len(self.slots)
        base = stable_hash(key) % n
        step = 1 + stable_hash("second:" + key) % (n - 1)
        for j in range(n):
            delta = (
                j
                if self.strategy == "linear"
                else j * j
                if self.strategy == "quadratic"
                else j * step
            )
            yield (base + delta) % n

    def get(self, key: str, default=None):
        for i in self._indices(key):
            cell = self.slots[i]
            if cell is _EMPTY:
                break
            if cell is not _DELETED and cell[0] == key:
                return cell[1]
        return default

    def _rehash(self, *, grow: bool):
        old = self.slots
        capacity = _prime(len(old) * 2) if grow else len(old)
        self.slots = [_EMPTY] * capacity
        self.count = self.used = 0
        for item in old:
            if item is not _EMPTY and item is not _DELETED:
                self.put(*item)

    def put(self, key: str, value: V):
        # Locate an existing key before checking capacity. Replacing a value
        # does not consume an empty slot, and a tombstone can be reused.
        tomb = None
        for i in self._indices(key):
            cell = self.slots[i]
            if cell is _DELETED and tomb is None:
                tomb = i
            elif cell is _EMPTY:
                if tomb is not None:
                    self.slots[tomb] = (key, value)
                    self.count += 1
                    return
                if (self.used + 1) / len(self.slots) > 0.45:
                    # Rebuild at the same size if deleted entries caused
                    # the threshold; only grow for genuinely live entries.
                    self._rehash(grow=(self.count + 1) / len(self.slots) > 0.45)
                    self.put(key, value)
                    return
                self.slots[i] = (key, value)
                self.count += 1
                self.used += 1
                return
            elif cell is not _DELETED and cell[0] == key:
                self.slots[i] = (key, value)
                return
        if tomb is not None:
            self.slots[tomb] = (key, value)
            self.count += 1
            return
        self._rehash(grow=True)
        self.put(key, value)

    def delete(self, key: str):
        for i in self._indices(key):
            cell = self.slots[i]
            if cell is _EMPTY:
                return False
            if cell is not _DELETED and cell[0] == key:
                self.slots[i] = _DELETED
                self.count -= 1
                return True
        return False


@dataclass(frozen=True)
class Claim:
    event_id: str
    claim_id: str
    version: int
    status: str
    billed_cents: int

    def __post_init__(self):
        if (
            not isinstance(self.event_id, str)
            or not self.event_id.strip()
            or not isinstance(self.claim_id, str)
            or not self.claim_id.strip()
            or type(self.version) is not int
            or self.version < 1
            or type(self.billed_cents) is not int
            or self.billed_cents < 0
            or not isinstance(self.status, str)
            or self.status not in {"pending", "approved", "denied", "adjusted"}
        ):
            raise ValueError("invalid claims event")


@dataclass
class Audit:
    replays: int
    event_conflicts: set[str]
    version_conflicts: set[str]
    current: dict[str, Claim]
    status_counts: dict[str, int]


def audit(events: list[Claim], *, optimized=True) -> Audit:
    # One event ID identifies immutable content; conflicts quarantine every associated claim.
    seen = ChainedHash[list[Claim]]() if optimized else None
    indexed_versions = ChainedHash[Claim]() if optimized else None
    prior: list[list[Claim]] = []
    versions: list[Claim] = []
    conflicts: set[str] = set()
    version_conflicts: set[str] = set()
    replays = 0
    current: dict[str, Claim] = {}
    for item in events:
        match = (
            seen.get(item.event_id)
            if optimized
            else next((p for p in prior if p[0].event_id == item.event_id), None)
        )
        if match is not None:
            if item in match:
                replays += 1
                continue
            conflicts.update(p.claim_id for p in match)
            conflicts.add(item.claim_id)
            match.append(item)
            # Still examine the version to keep the version-conflict report order-independent.
        elif optimized:
            seen.put(item.event_id, [item])
        else:
            prior.append([item])
        key = f"{len(item.claim_id)}:{item.claim_id}:{item.version}"
        same_version = (
            indexed_versions.get(key)
            if optimized
            else next(
                (
                    p
                    for p in versions
                    if p.claim_id == item.claim_id and p.version == item.version
                ),
                None,
            )
        )
        if same_version is not None:
            if (same_version.status, same_version.billed_cents) != (
                item.status,
                item.billed_cents,
            ):
                version_conflicts.add(item.claim_id)
        elif optimized:
            indexed_versions.put(key, item)
        else:
            versions.append(item)
        older = current.get(item.claim_id)
        # Tie-break identical payload by event ID for deterministic outputs.
        if older is None or (item.version, item.event_id) > (
            older.version,
            older.event_id,
        ):
            current[item.claim_id] = item
    for cid in conflicts | version_conflicts:
        current.pop(cid, None)
    return Audit(
        replays,
        conflicts,
        version_conflicts,
        current,
        dict(Counter(item.status for item in current.values())),
    )


def synthetic_events(n=1000, seed=42):
    if n < 1:
        raise ValueError("positive number of claims required")
    rng = random.Random(seed)
    out = []
    for i in range(n):
        cid = f"CL-{i:06d}"
        event = Claim(f"{cid}-1", cid, 1, "pending", rng.randint(5000, 200000))
        out.append(event)
        if i % 4 == 0:
            out.append(
                Claim(
                    f"{cid}-2",
                    cid,
                    2,
                    rng.choice(["approved", "denied"]),
                    event.billed_cents,
                )
            )
        if i % 7 == 0:
            out.append(event)
        if i % 41 == 0:
            out.append(Claim(f"{cid}-alt", cid, 1, "denied", event.billed_cents))
    rng.shuffle(out)
    return out


def write_csv(path: Path, data):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(Claim.__dataclass_fields__))
        writer.writeheader()
        writer.writerows(asdict(x) for x in data)


def read_csv(path: Path):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not set(Claim.__dataclass_fields__) <= set(reader.fieldnames or ()):
            raise ValueError("required CSV columns missing")
        events = []
        for row in reader:
            try:
                if None in row or any(
                    row[field] is None for field in Claim.__dataclass_fields__
                ):
                    raise ValueError("incorrect number of columns")
                events.append(
                    Claim(
                        row["event_id"],
                        row["claim_id"],
                        int(row["version"]),
                        row["status"],
                        int(row["billed_cents"]),
                    )
                )
            except (ValueError, TypeError) as error:
                raise ValueError(
                    f"invalid claims CSV at line {reader.line_num}: {error}"
                ) from error
        return events


class ClaimCache:
    """Bounded LRU cache on an immutable snapshot; replace cache after a new audit."""

    def __init__(self, current: dict[str, Claim], capacity=128):
        if capacity < 1:
            raise ValueError("positive capacity required")
        self.source = current.copy()
        self.cache = OrderedDict()
        self.capacity = capacity

    def get(self, claim_id):
        if claim_id not in self.cache:
            self.cache[claim_id] = self.source.get(claim_id)
            if len(self.cache) > self.capacity:
                self.cache.popitem(last=False)
        self.cache.move_to_end(claim_id)
        return self.cache[claim_id]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--generate", type=Path)
    parser.add_argument("--claims", type=int, default=1000)
    args = parser.parse_args()
    events = read_csv(args.csv) if args.csv else synthetic_events(args.claims)
    if args.generate:
        write_csv(args.generate, events)
    result = audit(events)
    print(
        f"Events={len(events)}, exact replays={result.replays}, event conflicts={len(result.event_conflicts)}, version conflicts={len(result.version_conflicts)}, current claims={len(result.current)}"
    )
    print("Status counts:", dict(sorted(result.status_counts.items())))


if __name__ == "__main__":
    main()
