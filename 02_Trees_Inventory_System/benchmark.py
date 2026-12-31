"""Same range queries across list and tree index; no dataset IO included."""

from itertools import accumulate
from random import Random
from statistics import median
from time import perf_counter

from trees import Fenwick, SegmentTree


def timed(fn, repeats=5):
    durations = []
    for _ in range(repeats):
        t = perf_counter()
        result = fn()
        durations.append((perf_counter() - t) * 1000)
    return median(durations), result


if __name__ == "__main__":
    rng = Random(42)
    n, q = 25_000, 2_000
    values = [rng.randrange(100, 2000) for _ in range(n)]
    ranges = [
        (start_index, rng.randrange(start_index + 1, n + 1))
        for start_index in (rng.randrange(n) for _ in range(q))
    ]
    s = SegmentTree(values)
    f = Fenwick(values)
    prefix = list(accumulate(values, initial=0))
    funcs = [
        (
            "List sum",
            lambda: [
                sum(values[start_index:end_index]) for start_index, end_index in ranges
            ],
        ),
        (
            "Prefix sum (static)",
            lambda: [
                prefix[end_index] - prefix[start_index]
                for start_index, end_index in ranges
            ],
        ),
        (
            "Segment tree",
            lambda: [
                s.query(start_index, end_index) for start_index, end_index in ranges
            ],
        ),
        (
            "Fenwick tree",
            lambda: [
                f.query(start_index, end_index) for start_index, end_index in ranges
            ],
        ),
    ]
    times = []
    for name, fn in funcs:
        times.append((name, *timed(fn)))
    assert all(x[2] == times[0][2] for x in times)
    print(
        f"Seed 42, {n:,} synthetic stock values, {q:,} identical range queries; median of 5 runs"
    )
    print("Index creation excluded (measured separately below); milliseconds")
    for label, ms, _ in times:
        print(f"{label}: {ms:.3f} ms")
    ms, _ = timed(lambda: list(accumulate(values, initial=0)))
    print(f"Prefix sum build: {ms:.3f} ms")
    for label, cls in [("Segment tree", SegmentTree), ("Fenwick tree", Fenwick)]:
        ms, _ = timed(lambda cls=cls: cls(values))
        print(f"{label} build: {ms:.3f} ms")
