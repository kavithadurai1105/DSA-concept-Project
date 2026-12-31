"""Telecom network expansion planning using disjoint sets and spanning forests."""

from __future__ import annotations

import argparse
import csv
import heapq
import random
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, order=True, slots=True)
class Link:
    cost: int
    source: int
    target: int


class DisjointSet:
    """Path halving and selectable union-by-rank or union-by-size."""

    def __init__(self, n: int, strategy: str = "size"):
        if n < 0 or strategy not in ("rank", "size"):
            raise ValueError("Invalid size or union strategy")
        self.parent = list(range(n))
        self.size = [1] * n
        self.rank = [0] * n
        self.strategy = strategy
        self.components = n

    def find(self, node: int) -> int:
        if not 0 <= node < len(self.parent):
            raise ValueError("Node out of range")
        while self.parent[node] != node:
            self.parent[node] = self.parent[self.parent[node]]
            node = self.parent[node]
        return node

    def union(self, left: int, right: int) -> bool:
        a, b = self.find(left), self.find(right)
        if a == b:
            return False
        weights = self.rank if self.strategy == "rank" else self.size
        if weights[a] < weights[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        if self.strategy == "rank" and self.rank[a] == self.rank[b]:
            self.rank[a] += 1
        self.components -= 1
        return True


class NaiveComponents:
    """Eager relabeling implementation for a same-workload comparison."""

    def __init__(self, n: int):
        if n < 0:
            raise ValueError("Invalid size")
        self.ids = list(range(n))
        self.components = n

    def union(self, a: int, b: int) -> bool:
        if not (0 <= a < len(self.ids) and 0 <= b < len(self.ids)):
            raise ValueError("Node out of range")
        x, y = self.ids[a], self.ids[b]
        if x == y:
            return False
        for i, label in enumerate(self.ids):
            if label == y:
                self.ids[i] = x
        self.components -= 1
        return True


def check_links(n: int, links: list[Link]) -> None:
    if n < 0:
        raise ValueError("Invalid node count")
    for link in links:
        if not (0 <= link.source < n and 0 <= link.target < n) or link.cost < 0:
            raise ValueError(f"Invalid link: {link}")


def kruskal(n: int, links: list[Link]) -> tuple[list[Link], int, int]:
    check_links(n, links)
    dsu = DisjointSet(n)
    selected = [edge for edge in sorted(links) if dsu.union(edge.source, edge.target)]
    return selected, sum(edge.cost for edge in selected), dsu.components


def prim(n: int, links: list[Link]) -> tuple[list[Link], int, int]:
    check_links(n, links)
    adj: list[list[tuple[int, int, int]]] = [[] for _ in range(n)]
    for edge in links:
        adj[edge.source].append((edge.cost, edge.source, edge.target))
        adj[edge.target].append((edge.cost, edge.target, edge.source))
    visited = set()
    selected = []
    components = 0
    for start in range(n):
        if start in visited:
            continue
        components += 1
        visited.add(start)
        heap = adj[start].copy()
        heapq.heapify(heap)
        while heap:
            weight, left, right = heapq.heappop(heap)
            if right in visited:
                continue
            visited.add(right)
            selected.append(Link(weight, left, right))
            for candidate in adj[right]:
                if candidate[2] not in visited:
                    heapq.heappush(heap, candidate)
    return selected, sum(edge.cost for edge in selected), components


def cycle_count(n: int, links: list[Link]) -> tuple[int, int]:
    check_links(n, links)
    sets = DisjointSet(n)
    redundant = sum(not sets.union(link.source, link.target) for link in links)
    return redundant, sets.components


def synthetic_links(n: int, extra_edges: int, seed: int = 42) -> list[Link]:
    """Deterministic invented candidate network; chain ensures connectivity."""
    if n < 0 or extra_edges < 0:
        raise ValueError("Invalid generator parameters")
    rng = random.Random(seed)
    pairs = {(i, i + 1) for i in range(n - 1)}
    target = min(n * (n - 1) // 2, len(pairs) + extra_edges)
    while len(pairs) < target:
        a, b = sorted(rng.sample(range(n), 2))
        pairs.add((a, b))
    return [Link(rng.randint(10, 250), a, b) for a, b in sorted(pairs)]


def load_links(path: Path) -> list[Link]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not {"cost", "source", "target"}.issubset(reader.fieldnames or ()):
            raise ValueError("Expected columns: source,target,cost")
        links = []
        for row in reader:
            try:
                links.append(
                    Link(int(row["cost"]), int(row["source"]), int(row["target"]))
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid integer link data at CSV line {reader.line_num}"
                ) from exc
        return links


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nodes", type=int, default=100)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    edges = (
        load_links(args.csv)
        if args.csv
        else synthetic_links(args.nodes, args.nodes * 3, args.seed)
    )
    forest, cost, groups = kruskal(args.nodes, edges)
    _, prim_cost, prim_groups = prim(args.nodes, edges)
    redundancy, _ = cycle_count(args.nodes, edges)
    if (cost, groups) != (prim_cost, prim_groups):
        raise RuntimeError("Prim and Kruskal forest results disagree")
    print(
        f"Data: {'user CSV' if args.csv else 'synthetic candidates (not real infrastructure)'}"
    )
    print(f"Sites: {args.nodes}; candidate links: {len(edges)}; components: {groups}")
    print(
        f"Selected links: {len(forest)}; total cost units: {cost}; redundant candidates: {redundancy}"
    )
    print("Independent Prim cross-check passed.")


if __name__ == "__main__":
    main()
