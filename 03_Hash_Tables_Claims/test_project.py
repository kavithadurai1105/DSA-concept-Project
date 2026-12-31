import random
import tempfile
import unittest
from pathlib import Path

import bit_lab as b
from main import (
    ChainedHash,
    Claim,
    ClaimCache,
    OpenHash,
    audit,
    read_csv,
    synthetic_events,
    write_csv,
)


class Tests(unittest.TestCase):
    def test_hash_variants(self):
        for table in [
            ChainedHash(),
            *(OpenHash(s) for s in ("linear", "quadratic", "double")),
        ]:
            for i in range(500):
                table.put(str(i), i)
            for i in range(500):
                self.assertEqual(table.get(str(i)), i)
            table.put("35", 99)
            self.assertEqual(table.get("35"), 99)
            self.assertIsNone(table.get("missing"))

    def test_tombstones(self):
        for s in ("linear", "quadratic", "double"):
            t = OpenHash(s)
            for i in range(50):
                t.put(str(i), i)
            self.assertTrue(t.delete("3"))
            self.assertIsNone(t.get("3"))
            t.put("3", 44)
            self.assertEqual(t.get("3"), 44)
            self.assertFalse(t.delete("xx"))

    def test_open_addressing_churn(self):
        for strategy in ("linear", "quadratic", "double"):
            table = OpenHash(strategy)
            for i in range(4):
                table.put(str(i), i)
            capacity = len(table.slots)
            table.put("0", 99)
            self.assertEqual(len(table.slots), capacity)
            self.assertEqual(table.get("0"), 99)
            for i in range(4):
                table.delete(str(i))
            for i in range(400):
                table.put(str(i), i)
                self.assertEqual(table.get(str(i)), i)
                self.assertTrue(table.delete(str(i)))
            self.assertEqual(len(table.slots), capacity)
            self.assertEqual(table.count, 0)

    def test_randomized_open_addressing(self):
        for strategy in ("linear", "quadratic", "double"):
            table = OpenHash(strategy, 3)
            expected = {}
            rng = random.Random(42)
            for _ in range(1000):
                key = str(rng.randrange(80))
                if rng.randrange(3):
                    value = rng.randrange(1000)
                    table.put(key, value)
                    expected[key] = value
                else:
                    self.assertEqual(table.delete(key), key in expected)
                    expected.pop(key, None)
                self.assertEqual(table.count, len(expected))
                for k, v in expected.items():
                    self.assertEqual(table.get(k), v)

    def test_csv_and_claim_validation(self):
        for values in (
            (" ", "A", 1, "pending", 100),
            ("e", "A", True, "pending", 100),
            ("e", "A", 1, "pending", 1.5),
        ):
            with self.assertRaises(ValueError):
                Claim(*values)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.csv"
            path.write_text(
                "event_id,claim_id,version,status,billed_cents\ne,A,1,pending\n"
            )
            with self.assertRaisesRegex(ValueError, "line 2"):
                read_csv(path)

    def test_replay_update_conflict(self):
        a = Claim("e1", "A", 1, "pending", 100)
        b = Claim("e2", "A", 2, "approved", 100)
        c = Claim("e3", "B", 1, "approved", 200)
        d = Claim("e4", "B", 1, "denied", 200)
        result = audit([b, a, a, c, d])
        self.assertEqual(result.replays, 1)
        self.assertEqual(result.current, {"A": b})
        self.assertEqual(result.version_conflicts, {"B"})

    def test_event_conflict(self):
        a = Claim("e", "A", 1, "pending", 100)
        b = Claim("e", "B", 1, "approved", 100)
        self.assertEqual(audit([a, b]).event_conflicts, {"A", "B"})
        self.assertFalse(audit([a, b]).current)

    def test_baseline_equivalence(self):
        events = synthetic_events(500)
        self.assertEqual(audit(events), audit(events, optimized=False))

    def test_csv_cache(self):
        events = synthetic_events(20)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data.csv"
            write_csv(path, events)
            self.assertEqual(read_csv(path), events)
        current = audit(events).current
        cache = ClaimCache(current, 1)
        for k, v in current.items():
            self.assertEqual(cache.get(k), v)
        self.assertLessEqual(len(cache.cache), 1)

    def test_bit_lab(self):
        self.assertEqual(b.count_bits(13), 3)
        self.assertTrue(b.power_of_two(8))
        self.assertFalse(b.power_of_two(0))
        self.assertEqual(len(b.subsets([1, 2, 3])), 8)
        self.assertEqual(b.get_bit(b.set_bit(0, 3), 3), 1)
        self.assertEqual(b.toggle_bit(b.clear_bit(3, 0), 1), 0)
        self.assertEqual(b.parity(3), 1)
        self.assertEqual(b.halve(b.double(7)), 7)
        self.assertEqual(b.xor_single([2, 3, 2]), 3)
        self.assertEqual(b.xor_swap(2, 4), (4, 2))
        self.assertEqual(b.truth_table()[3], (1, 1, 1, 1, 0, 0))


if __name__ == "__main__":
    unittest.main()
