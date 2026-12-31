import subprocess
import sys
from math import inf
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from zipfile import ZipFile

from graph import (
    Graph,
    bellman_ford,
    bfs,
    components,
    dfs,
    dijkstra,
    fewest_hops,
    floyd_warshall,
    has_cycle,
    is_bipartite,
    kosaraju,
    tarjan,
    topological_dfs,
    topological_kahn,
)
from transit import demonstration, disruption, load_gtfs, service_seconds


class GraphTests(TestCase):
    def setUp(self):
        self.graph = demonstration().graph

    def test_routes(self):
        self.assertEqual(fewest_hops(self.graph, "A", "C").path, ("A", "C"))
        expected = ("A", "B", "D", "C")
        self.assertEqual(dijkstra(self.graph, "A", "C").path, expected)
        self.assertEqual(dijkstra(self.graph, "A", "C").cost, 300)
        self.assertEqual(
            dijkstra(self.graph, "A", "C"), dijkstra(self.graph, "A", "C", naive=True)
        )
        self.assertEqual(dijkstra(self.graph, "A", "F").cost, inf)
        self.assertEqual(dijkstra(self.graph, "A", "A").path, ("A",))
        with self.assertRaises(KeyError):
            dijkstra(self.graph, "A", "unknown")

    def test_traversal(self):
        self.assertEqual(set(bfs(self.graph, "A")), set("ABCDE"))
        self.assertEqual(set(dfs(self.graph, "A")), set("ABCDE"))
        self.assertEqual(len(components(self.graph)), 2)

    def test_disruption(self):
        impact = disruption(self.graph, "A", "C", ["D"])
        self.assertEqual(impact["after"].cost, 480)
        self.assertEqual(impact["newly_unreachable"], ["E"])
        self.assertEqual(impact["already_unreachable"], ["F"])
        self.assertIn("D", self.graph.adj)
        # Previously unreachable, removed, and newly unreachable are disjoint.
        impact = disruption(self.graph, "A", "C", ["D", "F"])
        self.assertEqual(impact["already_unreachable"], [])
        self.assertEqual(impact["blocked"], ["D", "F"])
        with self.assertRaises(ValueError):
            disruption(self.graph, "A", "C", ["A"])

    def test_matrix_roundtrip(self):
        self.graph.add_edge("A", "B", 400)
        self.assertEqual(self.graph.adj["A"]["B"], 120)
        reconstructed = Graph.from_matrix(*self.graph.matrix())
        self.assertEqual(reconstructed.adj, self.graph.adj)
        g = Graph(directed=False, weighted=False)
        g.add_edge("x", "y", 2)
        self.assertEqual(g.adj, {"x": {"y": 1}, "y": {"x": 1}})
        with self.assertRaises(ValueError):
            Graph.from_matrix(["x", "y"], [[None, 1], [None, None]], directed=False)

    def test_scc_topological(self):
        for algorithm in [topological_dfs, topological_kahn]:
            order = algorithm(self.graph)
            self.assertTrue(
                all(order.index(u) < order.index(v) for u, v, _ in self.graph.edges())
            )
        self.graph.add_edge("C", "B")
        self.assertTrue(has_cycle(self.graph))
        for algorithm in [topological_dfs, topological_kahn]:
            with self.assertRaises(ValueError):
                algorithm(self.graph)
        expected = {frozenset(s) for s in [{"B", "C", "D"}, {"A"}, {"E"}, {"F"}]}
        self.assertEqual({frozenset(s) for s in tarjan(self.graph)}, expected)
        self.assertEqual({frozenset(s) for s in kosaraju(self.graph)}, expected)

    def test_undirected_cycle_and_bipartite(self):
        g = Graph(directed=False)
        g.add_edge("A", "B")
        g.add_edge("A", "C")
        self.assertFalse(has_cycle(g))
        self.assertTrue(is_bipartite(g))
        g.add_edge("B", "C")
        self.assertTrue(has_cycle(g))
        self.assertFalse(is_bipartite(g))

    def test_negative_edges(self):
        g = Graph()
        g.add_edge("A", "B", 4)
        g.add_edge("B", "C", -3)
        g.add_edge("A", "C", 2)
        self.assertEqual(bellman_ford(g, "A")["C"], 1)
        self.assertEqual(floyd_warshall(g)["A"]["C"], 1)
        with self.assertRaises(ValueError):
            dijkstra(g, "A", "C")
        g.add_edge("C", "B", 1)
        for f in [lambda: bellman_ford(g, "A"), lambda: floyd_warshall(g)]:
            with self.assertRaises(ValueError):
                f()

    def test_times(self):
        self.assertEqual(service_seconds("25:10:00"), 90600)
        for value in ["12:60:00", "bad", "-1:00:00"]:
            with self.assertRaises(ValueError):
                service_seconds(value)

    def test_gtfs_zip(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            with ZipFile(path, "w") as z:
                z.writestr(
                    "stops.txt",
                    "stop_id,stop_name\nA,Alpha\nB,Beta\nC,Gamma\nD,Delta\n",
                )
                z.writestr(
                    "trips.txt",
                    "trip_id,route_id,service_id\nt1,R,weekday\nt2,R,weekday\nt3,E,weekday\nt4,R,weekday\n",
                )
                z.writestr(
                    "stop_times.txt",
                    "trip_id,stop_id,stop_sequence,arrival_time,departure_time\n"
                    "t1,B,20,24:01:00,24:02:00\n"
                    "t2,D,20,23:59:00,23:59:00\n"
                    "t1,A,10,23:58:00,23:58:00\n"
                    "t3,A,10,24:00:30,24:00:30\n"
                    "t1,C,30,24:06:00,24:06:00\n"
                    "t2,A,10,23:58:20,23:58:20\n"
                    "t3,C,40,24:03:00,24:03:00\n"
                    "t4,A,1,24:00:00,24:00:00\n"
                    "t4,X,2,24:02:00,24:02:00\n"
                    "t4,C,3,24:03:00,24:03:00\n",
                )
            dataset = load_gtfs(path)
            self.assertEqual(dataset.trips_loaded, 3)
            self.assertEqual(dataset.invalid_segments, 1)
            self.assertEqual(
                set(dataset.graph.edges()),
                {("A", "B", 180), ("B", "C", 240), ("A", "D", 40), ("A", "C", 150)},
            )
            self.assertEqual(
                set(load_gtfs(path, route="E").graph.edges()), {("A", "C", 150)}
            )
            with self.assertRaises(ValueError):
                load_gtfs(path, route="missing")

    def test_gtfs_missing_and_partial_trips(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            with ZipFile(path, "w") as z:
                z.writestr("stops.txt", "stop_id,stop_name\nA,Alpha\nB,Beta\n")
                z.writestr(
                    "trips.txt", "trip_id,route_id,service_id\nt1,R,S\nt2,R,S\nt3,R,S\n"
                )
                z.writestr(
                    "stop_times.txt",
                    "trip_id,stop_id,stop_sequence,arrival_time,departure_time\n"
                    "t1,A,1,01:00:00,01:00:00\n"
                    "t1,B,2,01:01:00,01:01:00\n"
                    "t2,A,1,01:00:00,01:00:00\n"
                    "unknown,B,2,01:01:00,01:01:00\n",
                )
            dataset = load_gtfs(path)
            self.assertEqual(dataset.trips_loaded, 1)
            self.assertEqual(dataset.invalid_segments, 3)
            self.assertEqual(list(dataset.graph.edges()), [("A", "B", 60)])

    def test_duplicate_trip_ids(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            with ZipFile(path, "w") as z:
                z.writestr("stops.txt", "stop_id,stop_name\nA,Alpha\n")
                z.writestr("trips.txt", "trip_id,route_id,service_id\nt1,R,S\nt1,R,T\n")
            with self.assertRaisesRegex(ValueError, "duplicate trip ID"):
                load_gtfs(path)

    def test_no_usable_trips(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            with ZipFile(path, "w") as z:
                z.writestr("stops.txt", "stop_id,stop_name\nA,Alpha\n")
                z.writestr("trips.txt", "trip_id,route_id,service_id\nt1,R,S\n")
                z.writestr(
                    "stop_times.txt",
                    "trip_id,stop_id,stop_sequence,arrival_time,departure_time\n",
                )
            with self.assertRaisesRegex(ValueError, "no usable trips"):
                load_gtfs(path)

    def test_cli_custom_target_not_blocked(self):
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("main.py")),
                "--origin",
                "A",
                "--target",
                "D",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cost=240.0", result.stdout)
        self.assertNotIn("Disruption:", result.stdout)

    def test_cli_invalid_arguments(self):
        script = str(Path(__file__).with_name("main.py"))
        for args, expected in [
            (["--gtfs", "unused.zip", "--origin", "A"], "Specify both"),
            (["--route", "A"], "require --gtfs"),
            (["--gtfs", "missing.zip"], "No such file"),
            (
                ["--origin", "A", "--target", "C", "--block", "C"],
                "must remain available",
            ),
            (["--origin", "A", "--target", "Z"], "unknown vertices"),
        ]:
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, script, *args],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(expected, result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    main()
