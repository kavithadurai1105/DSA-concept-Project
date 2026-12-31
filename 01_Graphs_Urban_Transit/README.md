# Urban Transit Route & Disruption Analyzer

**Data structure:** Graphs | **Industry:** Public transportation

A static schedule-based analysis engine for route choice, reachability and disruption scenarios. It demonstrates why fewer stops does not necessarily mean lower running time.

## Business question

An operator needs to compare route choices and estimate which stops become unreachable when a node is blocked. An unordered list of station names cannot answer these relationship-based queries. Model each GTFS platform ID as a vertex and adjacent scheduled stop records as directed edges weighted by running seconds. Build a graph once, then answer multiple route scenarios.

## Run (Python 3.10+, standard library only)

Run the following commands in this folder:

~~~bash
python main.py
python -m unittest -v
python benchmark.py
~~~

The default scenario is **synthetic**, not a real MTA schedule. Its output:

- Fewest hops: A → C (1 hop).
- Lowest estimated running time: A → B → D → C (300 seconds).
- Removing D leaves the A → C express connection; running time rises to 480 seconds and E becomes newly unreachable. F was already unreachable.

## Real-world data workflow

Source: Metropolitan Transportation Authority (MTA), [developer resources](https://www.mta.info/developers), [regular NYC subway GTFS ZIP](https://rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip). Format: [GTFS Schedule reference](https://gtfs.org/documentation/schedule/reference/). The provider's snapshot changes; record download date, feed version and any route/service selection for reproducibility. Review source terms before redistribution. This repository does not include the live archive.

Download the ZIP locally as `gtfs_subway.zip` and run:

~~~bash
python main.py --gtfs gtfs_subway.zip --route A --list-stops
python main.py --gtfs gtfs_subway.zip --route A --origin STOP_ID --target STOP_ID --block BLOCKED_ID
~~~

Use actual platform IDs from the first command. The optional `--service` argument selects a specific `service_id` from `trips.txt`.

| Source CSV inside ZIP | Required fields | Type and purpose |
| --- | --- | --- |
| stops.txt | stop_id, stop_name | Strings; stable ID and display name |
| trips.txt | trip_id, route_id, service_id | String identifiers defining a scheduled trip |
| stop_times.txt | trip_id, stop_id, stop_sequence, arrival_time, departure_time | Strings, integer order, service-day time |

### Verified public feed sample

On 2026-12-31, the official regular subway ZIP downloaded successfully to a temporary local path (5,606,305 bytes). Its `feed_info.txt` identified *MTA New York City Transit*, language EN, service window 2026-11-01 to 2027-05-15, version `20261028-fall-2026-pick-with-long-term-supplements`. The actual command `python main.py --gtfs gtfs.zip --route A --list-stops` produced 940 loaded trips, 131 vertices, 149 directed edges, 2 weak components, 131 strongly connected components and 0 invalid records/segments. Example platform IDs: A02S (Inwood-207 St), A03S (Dyckman St), A05S (190 St). This validates real-feed ingestion, not real-time routing or complete schedule compatibility. The raw ZIP was removed afterward.

Record counts depend on the downloaded snapshot, so the CLI prints loaded trip, vertex, edge and invalid-record counts. It streams each CSV directly from ZIP and groups selected stop-time rows by trip. The grouping step consumes memory proportional to selected records; restrict the route/service when necessary.

### Engineering decisions

1. Validate required headers, duplicate/unknown IDs, numeric sequences and times. A GTFS time such as 25:10:00 is 90,600 seconds after the service-day origin. A generic wall-clock parser would fail.
2. Group records by trip and sort numerically by stop_sequence; never connect neighboring lines across trips. Omit a trip with a malformed stop observation rather than invent a connection. Flag negative durations instead of taking absolute values.
3. Add each ordered hop, retaining minimum observed scheduled running seconds for repeated edges. Unlike station names, IDs distinguish physically different platforms. Do not infer free transfers or reverse travel.
4. Use breadth-first search (BFS) for minimum hop count and heap-backed Dijkstra for lowest estimated nonnegative cost. Both return the path or an empty path and infinite cost for unreachable destinations.
5. Rebuild the graph without blocked vertices and compare reachability from the same origin; separate newly unreachable from previously unreachable and removed nodes.

The dataset loader is covered by a synthetic zipped GTFS-format fixture: an overnight trip departing at 23:58:00 and arriving at 24:01:00 produces a 180-second hop; shuffled records, express edges and corrupted trips are tested separately.

**Limitations:** this is not a live navigation service. It does not account for service-date calendars, waiting, transfers, platform access, timetable compatibility or real-time disruptions. Minimum observed times from different trips may not form a feasible itinerary. Node removal is a simplified blocked-node simulation; it cannot infer a physical track closure or the rules of a station-access restriction. The regular feed includes normal schedules, not most temporary service changes. All graph algorithms are code implemented manually without NetworkX.

## DSA concepts and complexity

Let V be vertices and E stored directed adjacency entries.

| Concept | Role | Time | Auxiliary space (excluding graph) |
| --- | --- | --- | --- |
| Adjacency list vs matrix | Sparse adjacency dictionary vs full square grid | list enumeration O(V+E); matrix generation O(V²+E) | O(V+E) vs O(V²) for representation |
| BFS (queue) | Reachability and minimum hops | O(V+E) | O(V) |
| DFS (stack) | Traversal | O(V+E) | O(V+E) worst case |
| Dijkstra (linear scan) | Reference weighted shortest path | O(V²+E) | O(V) |
| Dijkstra (heap) | Optimized sparse graph route query | O((V+E) log(V+E)) | O(V+E) |
| Components | Weak connectivity (undirected projection) | O(V+E) | O(V+E) |
| Tarjan / Kosaraju | Strongly connected components | O(V+E) | O(V+E) |
| Kahn / DFS topological sort | Dependency graph, directed acyclic graphs | O(V+E) | O(V) |
| Directed / undirected cycles | Back-edge or non-parent edge detection | O(V+E) | O(V) |
| Bipartite check | Two-coloring of the undirected projection | O(V+E) | O(V+E) |
| Bellman–Ford | Signed weights, reachable negative cycle detection | O(VE) | O(V+E) |
| Floyd–Warshall | All-pairs shortest path, negative cycle detection | O(V³) | O(V²) |

Directed/undirected and weighted/unweighted graph options, adjacency conversion, Tarjan, Kosaraju, cycle checks, topological sort (Kahn and DFS), bipartite check, Bellman–Ford and Floyd–Warshall are reusable functions with companion tests. Tarjan's recursive reference is suitable for smaller graphs because Python has a recursion limit; the iterative Kosaraju version is used in the transit CLI. Negative weights and dependency DAGs are separate companion examples, not invented transit times.

## Benchmark

Run `python benchmark.py` to compare the same route query on deterministic sparse synthetic graphs. Both implementations return the same answer before timing. Measurements are median of five runs and exclude graph construction. See [actual benchmark results](benchmark_results.txt); timing depends on hardware and load. For tiny graphs, a simple scan may be sufficient. All-vertex initialization and negative-weight validation are included in both methods.

## Interview questions

- Why use an adjacency list? A transit graph is sparse; a V×V matrix stores mostly nonexistent connections.
- BFS or Dijkstra? BFS minimizes hops; Dijkstra minimizes total nonnegative weight.
- Why not Dijkstra with negative weights? A settled vertex may later need a smaller distance; Bellman–Ford can relax edges repeatedly and flag reachable negative cycles.
- What changes when the dataset grows 100×? Matrix storage grows quadratically; heap processing better fits sparse graph queries. Trip grouping may dominate loader memory, so partition by trip or route.
- What if the station is closed but express trains pass through? Access closure and track blocking are different; our node removal is explicitly a simplified demonstration.
- Why validate before benchmarking? Comparisons of algorithms that solve different problems or yield different results are not meaningful.

## Repository files

- `graph.py`: graph representations and algorithm implementations
- `transit.py`: GTFS ingestion and disruption logic
- `main.py`: executable user entry point
- `test_project.py`: standard-library unit tests, including zipped fixture
- `benchmark.py`: reproducible same-query benchmark
- `benchmark_results.txt`: actual measured example

Status: Runnable demonstration and tested graph/loader components. Real dataset ingestion is supported as an explicit local input.
