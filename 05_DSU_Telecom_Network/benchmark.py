from statistics import median
from time import perf_counter

from main import DisjointSet, NaiveComponents, synthetic_links


def run(cls, n, links):
    start = perf_counter()
    sets = cls(n)
    accepted = sum(sets.union(e.source, e.target) for e in links)
    return accepted, sets.components, perf_counter() - start


if __name__ == "__main__":
    print("Synthetic same-workload union benchmark, median of 5 runs")
    for n in (500, 2000, 5000):
        edges = synthetic_links(n, n * 2)
        baseline = [run(NaiveComponents, n, edges) for _ in range(5)]
        optimized = [run(DisjointSet, n, edges) for _ in range(5)]
        assert all(x[:2] == y[:2] for x, y in zip(baseline, optimized, strict=True))
        a, b = median(x[2] for x in baseline), median(x[2] for x in optimized)
        print(f"n={n}, edges={len(edges)}: relabel={a:.6f}s DSU={b:.6f}s")
