# Telecom Network Connectivity Optimizer

## Executive brief
A telecom operator evaluating candidate fibre connections needs to connect as many sites as possible at minimum installation cost, while detecting redundant links and isolated groups. This project implements a **minimum spanning forest** (MSF) with Union-Find and Kruskal's algorithm; an independent Prim calculation validates total cost and component count. An MSF connects each reachable component, rather than promising that an inherently disconnected network can be connected.

## Run
Python 3.10+; standard library only.

```bash
python main.py
python main.py --nodes 5 --csv data/example_links.csv
python -m unittest -v
python benchmark.py
```

### Dataset and assumptions

| Input | Meaning |
|---|---|
| source, target | Zero-based site IDs in the range 0..nodes-1 |
| cost | Nonnegative integer cost units; not a commercial quote |

The default generator uses seed 42 to create a chain plus random distinct undirected links with synthetic costs. The sample CSV is wholly invented for teaching, not actual carrier infrastructure. Node count is supplied explicitly so isolated sites are included. For real planning, replace the CSV with authorised engineering estimates validated for topology, rights of way, capacity, and geographic constraints; none are assumed here.

### Example verified result
With 100 nodes and default seed, 399 candidate links produce 99 selected links, cost 5031 cost units and one connected component. Processing the full candidate graph yields 300 redundant (cycle-forming) links. Prim independently agrees. This is a synthetic output, not a real engineering forecast.

## Implementation and reasoning
1. **DSU:** initialize each site as its own parent. Find uses path halving (a path compression variant); union supports attaching by component size or rank.
2. **Components and cycle detection:** a link is redundant when its endpoints already have the same representative.
3. **Kruskal:** sort by ascending cost, accept edges only when they connect separate components.
4. **Prim:** adjacency lists and a min-heap expand the lowest-cost frontier from each unvisited site. Compare forest cost and component count. Tied costs can produce different valid trees.

| Algorithm | Time | Extra memory |
|---|---|---|
| Naive component relabel | O(V) per successful union | O(V) |
| Union-Find (rank or size + compression) | Amortized O(α(V)) per operation | O(V) |
| Kruskal | O(E log E) | O(V+E) |
| Lazy heap Prim | O((V+E) log(E+1)) | O(V+E) |

α is the inverse Ackermann function, effectively very small for practical sizes. Prim uses a forest loop for disconnected input. Neither method optimizes capacity, redundancy for resilience, latency, or engineering constraints; connectivity at minimum cost may be insufficient for a production network.

### Benchmark
`benchmark.py` compares eager relabeling with Union-Find for the same fixed-seed link workload, including identical initializations, union operations and result assertions, excluding generation. See [BENCHMARK.txt](BENCHMARK.txt) for actual local Python 3.12 measurements (median of five, seconds; shared machine, not universal throughput).

### Interview guide
- Why does union-by-rank not equal union-by-size? Rank approximates tree depth; size measures membership.
- Why does Kruskal skip edges within a component? Such an edge would introduce a cycle without connecting additional vertices.
- Why compare cost, not edge identity, with Prim? Multiple equally optimal forests may exist.
- What if a telecom site needs two independent paths? A spanning forest alone cannot deliver redundancy; extend with survivability constraints.
