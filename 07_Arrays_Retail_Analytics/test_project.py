import csv
import random
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import algorithms as a
from main import synthetic_rows
from retail import (
    FIELDS,
    DailySales,
    DifferenceArray,
    DynamicDifferenceArray,
    PrefixSales,
    parse,
    rows,
)


def row(**changes):
    result = dict(
        zip(
            FIELDS,
            ("001", "X", "Product", 2, "2011-01-01", "1.23", "", "UK"),
            strict=True,
        )
    )
    result.update(changes)
    return result


class RetailTests(unittest.TestCase):
    def test_signed_and_customer(self):
        self.assertEqual(parse(row(Invoice="C123", Quantity=-2)).line_pence, -246)
        self.assertEqual(parse(row(Invoice="C123", Quantity=2)).line_pence, 246)
        self.assertIsNone(parse(row()).customer)
        self.assertEqual(parse(row(Price="1.005", Quantity=1)).line_pence, 100)

    def test_validation(self):
        for change in (
            {"Quantity": "NaN"},
            {"Price": "Infinity"},
            {"Quantity": "1.5"},
            {"Invoice": ""},
            {"InvoiceDate": "invalid"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse(row(**change))

    def test_precision_and_decimal_overflow(self):
        self.assertEqual(
            parse(
                row(Quantity=1, Price="0.0050000000000000000000000000000000000001")
            ).line_pence,
            1,
        )
        self.assertEqual(
            parse(
                row(Quantity=1, Price="0.0049999999999999999999999999999999999999")
            ).line_pence,
            0,
        )
        data = DailySales.ingest([row(), row(Price="1e999999999")])
        self.assertEqual((data.accepted, data.rejected), (1, 1))

    def test_ambiguous_schema_and_extra_csv_values(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            with path.open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow((*FIELDS, "InvoiceNo"))
            with self.assertRaises(ValueError):
                list(rows(path))
            with path.open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(FIELDS)
                writer.writerow(row().values())
                writer.writerow((*row().values(), "extra"))
            data = DailySales.ingest(rows(path))
            self.assertEqual((data.accepted, data.rejected), (1, 1))

    def test_ingestion_calendar_and_duplicates(self):
        data = DailySales.ingest(
            [
                row(),
                row(),
                row(Invoice="C24", Quantity=-2, InvoiceDate="2011-01-03"),
                row(Price="NaN"),
            ]
        )
        self.assertEqual(
            data.dates, (date(2011, 1, 1), date(2011, 1, 2), date(2011, 1, 3))
        )
        self.assertEqual(data.values, [492, 0, -246])
        self.assertEqual(data.accepted, 3)
        self.assertEqual(data.rejected, 1)
        self.assertEqual(data.missing_customer, 3)
        self.assertEqual(data.cancellations, 1)
        self.assertEqual([sum(r) for r in data.matrix], data.values)

    def test_csv_loader(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"
            with path.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerow(row())
            self.assertEqual(DailySales.ingest(rows(path)).values, [246])

    def test_fixture_is_reproducible(self):
        self.assertEqual(
            DailySales.ingest(synthetic_rows(days=50)),
            DailySales.ingest(synthetic_rows(days=50)),
        )

    def test_prefix_equivalence(self):
        rng = random.Random(32)
        p = PrefixSales([rng.randint(-99, 99) for _ in range(35)])
        for lo in range(36):
            for hi in range(lo, 36):
                self.assertEqual(p.query(lo, hi), p.scan(lo, hi))
        with self.assertRaises(IndexError):
            p.query(-1, 4)

    def test_difference_boundaries(self):
        d = DifferenceArray(5)
        d.add(0, 5, 10)
        d.add(2, 4, -2)
        d.add(3, 3, 100)
        self.assertEqual(d.materialize(), [10, 10, 8, 8, 10])
        dd = DynamicDifferenceArray(2)
        dd.add(0, 2, 3)
        dd.extend(2)
        dd.add(1, 3, 1)
        self.assertEqual(dd.materialize(), [3, 4, 1, 0])

    def test_sliding_kadane_pair_rotation(self):
        values = [5, -2, 8, -1, 4]
        self.assertEqual(a.sliding_max_sum(values, 2), (2, 7))
        self.assertEqual(a.kadane([-3, -1, -6]), (1, 2, -1))
        self.assertEqual(a.kadane([3, -1, 4, -8]), (0, 3, 6))
        self.assertEqual(a.two_sum_sorted([-1, 0, 2, 4], 3), (0, 3))
        self.assertIsNone(a.two_sum_sorted([], 3))
        self.assertEqual(a.rotate([1, 2, 3], -1), [2, 3, 1])
        self.assertEqual(a.transpose([[1, 2, 3], [4, 5, 6]]), [[1, 4], [2, 5], [3, 6]])
        self.assertEqual(
            a.rotate_matrix([[1, 2, 3], [4, 5, 6]]), [[4, 1], [5, 2], [6, 3]]
        )

    def test_search(self):
        values = [-2, -2, 0, 2, 5, 5, 6]
        for fn in (
            a.linear_search,
            a.binary_search,
            a.binary_recursive,
            a.exponential_search,
            a.ternary_search,
        ):
            for target in range(-4, 9):
                index = fn(values, target)
                self.assertEqual(index != -1, target in values)
                if index != -1:
                    self.assertEqual(values[index], target)
            self.assertEqual(fn([], 0), -1)
        self.assertEqual(a.binary_on_answer(0, 100, lambda x: x * x >= 33), 6)
        self.assertEqual(a.rotated_search([1, 1, 5, 1], 5), 2)
        self.assertEqual(a.rotated_search([1, 1, 5, 1], 7), -1)

    def test_binary_search_interval_boundaries(self):
        for search in (a.binary_search, a.binary_recursive):
            self.assertEqual(search([1, 2, 2, 3], 2, 2, 4), 2)
            self.assertEqual(search([1, 2, 2, 3], 2, 0, 1), -1)
            self.assertEqual(search([1, 2, 2, 3], 2, 2, 2), -1)
            for lo, hi in ((-1, 4), (3, 2), (0, 5)):
                with (
                    self.subTest(search=search.__name__, lo=lo, hi=hi),
                    self.assertRaises(IndexError),
                ):
                    search([1, 2, 2, 3], 2, lo, hi)

    def test_sorting_and_select(self):
        rng = random.Random(26)
        cases = [
            [],
            [1],
            [3] * 20,
            list(range(10))[::-1],
            [rng.randint(-50, 50) for _ in range(90)],
        ]
        for fn in (
            a.bubble_sort,
            a.selection_sort,
            a.insertion_sort,
            a.merge_sort,
            a.quicksort,
            a.heap_sort,
            a.counting_sort,
            a.radix_sort,
            a.bucket_sort,
        ):
            for case in cases:
                with self.subTest(fn=fn.__name__, case=case):
                    self.assertEqual(fn(case), sorted(case))
        for case in cases[1:]:
            for k in range(len(case)):
                self.assertEqual(a.quickselect(case, k), sorted(case)[k])
        with self.assertRaises(ValueError):
            a.counting_sort([0, 10**9])
        self.assertEqual(a.lis_length([3, 1, 2, 2, 7]), 3)


if __name__ == "__main__":
    unittest.main()
