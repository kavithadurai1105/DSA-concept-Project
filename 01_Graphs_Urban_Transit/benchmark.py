"""Compare identical route queries on a deterministic synthetic sparse graph."""

from statistics import median
from time import perf_counter

from graph import Graph, dijkstra


def synthetic_graph(n: int) -> Graph:
    g = Graph()
    for i in range(n):
        g.add_vertex(str(i))
    for i in range(n - 1):
        g.add_edge(str(i), str(i + 1), 1)
        if i + 2 < n:
            g.add_edge(str(i), str(i + 2), 3)
    return g


def measure(g, start, end, naive):
    samples = []
    for _ in range(5):
        t = perf_counter()
        dijkstra(g, start, end, naive=naive)
        samples.append(perf_counter() - t)
    return median(samples)


def main():
    print("Synthetic sparse graph; same query; median of five runs; seconds")
    for n in [100, 500, 1000]:
        g = synthetic_graph(n)
        end = str(n - 1)
        assert dijkstra(g, "0", end) == dijkstra(g, "0", end, naive=True)
        slower = measure(g, "0", end, True)
        faster = measure(g, "0", end, False)
        print(
            f"{n:4d} vertices | scan {slower:.6f}s | heap {faster:.6f}s | ratio {slower / faster:.2f}x"
        )


if __name__ == "__main__":
    main()
