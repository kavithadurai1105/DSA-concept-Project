import unittest
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

from main import (
    CircularQueue,
    Task,
    activity_selection,
    breadth_first,
    deadline_jobs,
    fractional_knapsack,
    greedy_coins,
    hhmm_to_minutes,
    huffman_codes,
    load_bts,
    minimum_platforms,
    optimal_coins,
    simulate,
    synthetic_tasks,
)


class AirportTests(unittest.TestCase):
    def test_circular_wrap(self):
        q = CircularQueue(2)
        q.enqueue(1)
        q.enqueue(2)
        with self.assertRaises(OverflowError):
            q.enqueue(3)
        self.assertEqual(q.dequeue(), 1)
        q.enqueue(3)
        self.assertEqual([q.dequeue(), q.dequeue()], [2, 3])
        with self.assertRaises(IndexError):
            q.dequeue()

    def test_dispatch(self):
        tasks = [Task("first", 0, 4, 1), Task("slow", 1, 4, 5), Task("urgent", 1, 2, 1)]
        self.assertEqual(
            [x[0] for x in simulate(tasks, "fifo", 1)["schedule"]],
            ["first", "slow", "urgent"],
        )
        self.assertEqual(
            [x[0] for x in simulate(tasks, "priority", 1)["schedule"]],
            ["first", "urgent", "slow"],
        )

    def test_simultaneous_arrivals_after_idle(self):
        tasks = [
            Task("A", 5, 2, 5),
            Task("B", 5, 3, 1),
            Task("C", 20, 2, 5),
            Task("D", 20, 3, 1),
        ]
        for mode in ("fifo", "priority"):
            with self.subTest(mode=mode):
                schedule = simulate(tasks, mode, 2)["schedule"]
                self.assertEqual([r[2] for r in schedule], [5, 5, 20, 20])
                self.assertEqual([r[-1] for r in schedule], [0, 0, 0, 0])
                self.assertEqual(
                    [r[0] for r in schedule],
                    ["A", "B", "C", "D"] if mode == "fifo" else ["B", "A", "D", "C"],
                )
                for crew in range(2):
                    sequence = [r for r in schedule if r[1] == crew]
                    self.assertTrue(all(a[3] <= b[2] for a, b in pairwise(sequence)))

    def test_parallel_schedule(self):
        tasks = synthetic_tasks()
        for mode in ("fifo", "priority"):
            result = simulate(tasks, mode, 3)
            self.assertEqual(result["tasks"], len(tasks))
            self.assertEqual(len({row[0] for row in result["schedule"]}), len(tasks))
            for crew in range(3):
                seq = [r for r in result["schedule"] if r[1] == crew]
                self.assertTrue(all(a[3] <= b[2] for a, b in pairwise(seq)))
            self.assertTrue(all(r[-1] >= 0 for r in result["schedule"]))

    def test_sparse_and_empty_schedule(self):
        for mode in ("fifo", "priority"):
            self.assertEqual(simulate([], mode, 2)["schedule"], [])
            for seed in range(10):
                tasks = synthetic_tasks(30, seed)
                self.assertEqual(tasks, synthetic_tasks(30, seed))
                result = simulate(tasks, mode, 7)
                starts = [r[2] for r in result["schedule"]]
                self.assertEqual(starts, sorted(starts))
                self.assertTrue(all(r[-1] >= 0 for r in result["schedule"]))
                for crew in range(7):
                    rows = [r for r in result["schedule"] if r[1] == crew]
                    self.assertTrue(all(a[3] <= b[2] for a, b in pairwise(rows)))

    def test_invalid_tasks(self):
        with self.assertRaises(ValueError):
            synthetic_tasks(-1)
        for tasks in (
            [Task("A", -1, 2, 1)],
            [Task("A", 1, 0, 1)],
            [Task("A", 1, 2, 0)],
            [Task("", 1, 2, 1)],
            [Task("A", 0, 2, 1), Task("A", 2, 2, 1)],
        ):
            with self.assertRaises(ValueError):
                simulate(tasks)

    def test_invalid_bts_csv(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.csv"
            for contents in (
                "DEST,FL_DATE\nATL,2025-01-01\n",
                "FL_DATE,DEST,CRS_ARR_TIME\n2025-01-01,ATL\n",
                "FL_DATE,DEST,CRS_ARR_TIME,CANCELLED\n2025-01-01,ATL,1000,nan\n",
                "FL_DATE,DEST,CRS_ARR_TIME\n2025-01-01,ATL,1270\n",
            ):
                path.write_text(contents, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_bts(path, "ATL", "2025-01-01")

    def test_iterable_inputs(self):
        self.assertEqual(fractional_knapsack(iter([(10, 60), (20, 100)]), 10), 60)
        self.assertEqual(deadline_jobs(iter([("A", 1, 20)])), [("A", 20)])
        self.assertEqual(greedy_coins(iter([1, 3, 4]), 6), 3)
        self.assertEqual(optimal_coins(iter([1, 3, 4]), 6), 2)

    def test_greedy_examples(self):
        self.assertEqual(activity_selection([(0, 2), (1, 5), (2, 4)]), [(0, 2), (2, 4)])
        self.assertEqual(fractional_knapsack([(10, 60), (20, 100), (30, 120)], 50), 240)
        self.assertEqual(
            sum(
                p for _, p in deadline_jobs([("A", 2, 100), ("B", 1, 19), ("C", 2, 27)])
            ),
            127,
        )
        self.assertEqual(minimum_platforms([(0, 2), (1, 3), (2, 4)]), 2)
        self.assertEqual(
            (greedy_coins([1, 3, 4], 6), optimal_coins([1, 3, 4], 6)), (3, 2)
        )

    def test_huffman_and_bfs(self):
        codes = huffman_codes("aaaabbc")
        self.assertTrue(
            all(
                not b.startswith(a)
                for a in codes.values()
                for b in codes.values()
                if a != b
            )
        )
        self.assertEqual(huffman_codes("aaa"), {"a": "0"})
        self.assertEqual(breadth_first({1: [2, 3], 2: [3, 4]}, 1), [1, 2, 3, 4])

    def test_bts_schema_fixture(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "sample.csv"
            p.write_text(
                "FL_DATE,DEST,CRS_ARR_TIME,CANCELLED\n2025-01-01,ATL,0930,0\n2025-01-01,JFK,1200,0\n2025-01-01,ATL,1130,1\n"
            )
            tasks = load_bts(p, "ATL", "2025-01-01")
            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0].arrival, 570)

    def test_times(self):
        self.assertEqual(hhmm_to_minutes("945"), 585)
        self.assertEqual(hhmm_to_minutes("2400"), 1440)
        with self.assertRaises(ValueError):
            hhmm_to_minutes("2460")


if __name__ == "__main__":
    unittest.main()
