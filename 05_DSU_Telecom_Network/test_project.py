import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from main import (
    DisjointSet,
    Link,
    NaiveComponents,
    cycle_count,
    kruskal,
    load_links,
    prim,
    synthetic_links,
)


class NetworkTests(unittest.TestCase):
    def test_union_strategies(self):
        for strategy in ("size", "rank"):
            dsu = DisjointSet(6, strategy)
            self.assertTrue(dsu.union(1, 2))
            self.assertTrue(dsu.union(3, 4))
            self.assertTrue(dsu.union(1, 4))
            self.assertFalse(dsu.union(2, 3))
            self.assertEqual(dsu.find(4), dsu.find(2))
            self.assertEqual(dsu.components, 3)

    def test_known_tree(self):
        edges = [Link(1, 0, 1), Link(4, 0, 2), Link(2, 1, 2), Link(5, 2, 3)]
        for method in (kruskal, prim):
            tree, cost, components = method(4, edges)
            self.assertEqual((len(tree), cost, components), (3, 8, 1))
        self.assertEqual(cycle_count(4, edges), (1, 1))

    def test_disconnected_and_empty(self):
        for method in (kruskal, prim):
            self.assertEqual(method(4, [Link(2, 0, 1)])[1:], (2, 3))
            self.assertEqual(method(0, []), ([], 0, 0))

    def test_bad_link(self):
        with self.assertRaises(ValueError):
            kruskal(2, [Link(1, 1, 2)])

    def test_node_bounds(self):
        for cls in (DisjointSet, NaiveComponents):
            with self.assertRaises(ValueError):
                cls(-1)
            sets = cls(2)
            for node in (-1, 2):
                with self.assertRaises(ValueError):
                    sets.union(0, node)
            self.assertEqual(sets.components, 2)
        for method in (kruskal, prim, cycle_count):
            for edge in (Link(1, -1, 0), Link(1, 0, 2), Link(-1, 0, 1)):
                with self.assertRaises(ValueError):
                    method(2, [edge])

    def test_duplicate_and_self_loop(self):
        edges = [Link(5, 0, 1), Link(2, 1, 0), Link(2, 1, 0), Link(0, 1, 1)]
        for method in (kruskal, prim):
            forest, cost, components = method(3, edges)
            self.assertEqual((len(forest), cost, components), (1, 2, 2))
        self.assertEqual(cycle_count(3, edges), (3, 2))

    def test_csv_schema(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "links.csv"
            for contents in (
                "source,target\n0,1\n",
                "source,target,cost\n0,1\n",
                "source,target,cost\n0,1,bad\n",
            ):
                path.write_text(contents, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_links(path)
            path.write_text("source,target,cost\n0,1,2\n", encoding="utf-8")
            self.assertEqual(load_links(path), [Link(2, 0, 1)])

    def test_generator_determinism(self):
        self.assertEqual(synthetic_links(20, 30, 7), synthetic_links(20, 30, 7))
        self.assertEqual(synthetic_links(1, 100, 7), [])
        self.assertEqual(len(synthetic_links(5, 100, 7)), 10)

    def test_random_crosscheck(self):
        for n in range(1, 30):
            edges = synthetic_links(n, 30)
            self.assertEqual(kruskal(n, edges)[1:], prim(n, edges)[1:])


if __name__ == "__main__":
    unittest.main()
