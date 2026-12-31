import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from random import Random

from dp import (
    coin_change,
    equal_partition,
    fibonacci_memo,
    fibonacci_tab,
    knapsack,
    matrix_chain,
    subset_sum,
)
from main import BOM, Occurrence, Part, generate_data, load_data, validate, write_data
from trees import (
    Fenwick,
    LazySegmentTree,
    RangeFenwick,
    SearchTree,
    SegmentTree,
    height,
)


class TreesTest(unittest.TestCase):
    def test_bst_traversals(self):
        t = SearchTree()
        for k in [4, 2, 6, 1, 3, 5, 7]:
            t.insert(k, str(k))
        self.assertEqual(t.traverse(), list(range(1, 8)))
        self.assertEqual(t.traverse("preorder"), [4, 2, 1, 3, 6, 5, 7])
        self.assertEqual(t.traverse("postorder"), [1, 3, 2, 5, 7, 6, 4])
        self.assertEqual(t.traverse("level"), [4, 2, 6, 1, 3, 5, 7])
        self.assertEqual(height(t.root), 3)
        self.assertEqual(t.depth(7), 2)
        t.delete(4)
        self.assertEqual(t.traverse(), [1, 2, 3, 5, 6, 7])
        t.insert(5, "changed")
        self.assertEqual(t.search(5).value, "changed")
        self.assertIsNone(t.search(4))
        t.delete(1)
        t.delete(2)
        self.assertEqual(t.traverse(), [3, 5, 6, 7])

    def test_avl_rotations(self):
        for keys in ([3, 2, 1], [1, 2, 3], [3, 1, 2], [1, 3, 2]):
            t = SearchTree(True)
            for k in keys:
                t.insert(k, str(k))
            self.assertEqual(t.root.key, 2)

    def test_avl_many_mutations(self):
        t = SearchTree(True)
        keys = list(range(500))
        for k in keys:
            t.insert(k, str(k))
        for k in keys[::3]:
            t.delete(k)
        self.assertEqual(t.traverse(), [k for k in keys if k % 3])

        def check(n):
            if not n:
                return 0
            a, b = check(n.left), check(n.right)
            self.assertLessEqual(abs(a - b), 1)
            self.assertEqual(n.height, 1 + max(a, b))
            return n.height

        check(t.root)

    def test_range_indexes(self):
        a = [5, -3, 7, 0, 6]
        s, f = SegmentTree(a), Fenwick(a)
        for start_index in range(6):
            for end_index in range(start_index, 6):
                self.assertEqual(
                    s.query(start_index, end_index), sum(a[start_index:end_index])
                )
                self.assertEqual(
                    f.query(start_index, end_index), sum(a[start_index:end_index])
                )
        s.set(2, 2)
        f.add(2, -5)
        self.assertEqual(s.query(0, 5), 10)
        self.assertEqual(f.query(0, 5), 10)
        for t in (s, f):
            with self.assertRaises(IndexError):
                t.query(-1, 4)

    def test_range_updates(self):
        rng = Random(19)
        a = [rng.randrange(10) for _ in range(30)]
        s, f = LazySegmentTree(a), RangeFenwick(a)
        for _ in range(50):
            start_index = rng.randrange(30)
            end_index = rng.randrange(start_index, 31)
            d = rng.randrange(-4, 6)
            s.add_range(start_index, end_index, d)
            f.add_range(start_index, end_index, d)
            for i in range(start_index, end_index):
                a[i] += d
            self.assertEqual(s.query(0, 30), sum(a))
            self.assertEqual(
                f.query(start_index, end_index), sum(a[start_index:end_index])
            )
            self.assertEqual(
                s.query(start_index, end_index), sum(a[start_index:end_index])
            )


class InventoryTest(unittest.TestCase):
    def test_shared_sku_and_rollup(self):
        parts = [
            Part(1, "assembly", 30, 100),
            Part(2, "subassembly", 10, 300),
            Part(3, "bolt", 2, 10),
        ]
        rows = [
            Occurrence(1, None, 1, 1),
            Occurrence(2, 1, 2, 2),
            Occurrence(3, 2, 3, 3),
            Occurrence(4, 1, 3, 4),
        ]
        b = BOM(parts, rows)
        self.assertEqual(b.rollup(), (100, {3: 10}))
        self.assertEqual(b.lca(2, 3), 2)
        self.assertEqual(b.lca(3, 4), 1)

    def test_invalid_bom(self):
        p = [Part(1, "assembly", 1, 1)]
        with self.assertRaises(ValueError):
            validate(
                p,
                [
                    Occurrence(1, None, 1, 1),
                    Occurrence(2, 3, 1, 1),
                    Occurrence(3, 2, 1, 1),
                ],
            )
        with self.assertRaises(ValueError):
            validate(p, [Occurrence(1, None, 2, 1)])

    def test_deep_bom(self):
        parts = [Part(1, "component", 1, 5)]
        bom = [Occurrence(1, None, 1, 1)]
        bom.extend(Occurrence(i, i - 1, 1, 1) for i in range(2, 2001))
        hierarchy = BOM(parts, bom)
        self.assertEqual(hierarchy.rollup(), (5, {1: 1}))
        self.assertEqual(hierarchy.lca(101, 2000), 101)

    def test_csv_schema_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            write_data(path, *generate_data(42, 20))
            for malformed in (
                "sku,description,on_hand,cost_cents\n1,bolt,2\n",
                "sku,description,on_hand,cost_cents\n1,bolt,2,5,extra\n",
                "sku,on_hand,cost_cents\n1,2,5\n",
                "sku,description,on_hand,cost_cents\n1,bolt,invalid,5\n",
            ):
                (path / "inventory.csv").write_text(malformed)
                with self.assertRaisesRegex(ValueError, "inventory.csv"):
                    load_data(path)

    def test_cli_custom_data_and_shortages(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            args = [
                sys.executable,
                str(Path(__file__).with_name("main.py")),
                "--data",
                folder,
            ]
            missing = subprocess.run(args, capture_output=True, text=True, check=False)
            self.assertNotEqual(missing.returncode, 0)
            self.assertFalse((path / "inventory.csv").exists())
            write_data(path, [Part(1, "bolt", 3, 5)], [Occurrence(1, None, 1, 8)])
            result = subprocess.run(args, capture_output=True, text=True, check=True)
            self.assertIn("Loaded dataset", result.stdout)
            self.assertNotIn("Generated synthetic", result.stdout)
            self.assertIn("Leaf unit shortages (original stock): {1: 5}", result.stdout)

    def test_dataset_roundtrip(self):
        sample = generate_data(42, 50)
        with tempfile.TemporaryDirectory() as f:
            write_data(Path(f), *sample)
            self.assertEqual(load_data(Path(f)), sample)
        self.assertEqual(sample, generate_data(42, 50))


class DPTest(unittest.TestCase):
    def test_fibonacci(self):
        for n in range(20):
            self.assertEqual(fibonacci_memo(n), fibonacci_tab(n))
        self.assertEqual(fibonacci_tab(10), 55)

    def test_knapsack(self):
        self.assertEqual(knapsack([(2, 4), (3, 5)], 6), 9)
        self.assertEqual(knapsack([(2, 4), (3, 5)], 6, True), 12)

    def test_coin_change(self):
        self.assertEqual(coin_change([1, 2, 5], 5), (1, 4))
        self.assertEqual(coin_change([2], 3), (None, 0))
        self.assertEqual(coin_change([], 0), (0, 1))

    def test_partitions(self):
        self.assertTrue(subset_sum([2, 3, 7], 5))
        self.assertFalse(subset_sum([2, 3, 7], 6))
        self.assertTrue(equal_partition([1, 5, 11, 5]))
        self.assertFalse(equal_partition([1, 2, 5]))

    def test_matrix_chain(self):
        self.assertEqual(matrix_chain([10, 30, 5, 60]), 4500)


if __name__ == "__main__":
    unittest.main()
