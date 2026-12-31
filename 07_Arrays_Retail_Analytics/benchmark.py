"""Same queries and daily-sales input; no data-loading time mixed into index benchmark."""

import platform
import random

from main import synthetic_rows
from medianbench import timed
from retail import DailySales, DifferenceArray, PrefixSales


def main():
    data = DailySales.ingest(synthetic_rows(days=730))
    index = PrefixSales(data.values)
    rng = random.Random(811)
    n = len(data.values)
    queries = [
        sorted((rng.randrange(n + 1), rng.randrange(n + 1))) for _ in range(4000)
    ]

    def scan():
        return [
            index.scan(start_index, end_index) for start_index, end_index in queries
        ]

    def prefix():
        return [
            index.query(start_index, end_index) for start_index, end_index in queries
        ]

    assert scan() == prefix()
    ops = [
        (start_index, end_index, rng.randint(-999, 999))
        for start_index, end_index in queries
    ]

    def naive():
        output = [0] * n
        for start_index, end_index, d in ops:
            for i in range(start_index, end_index):
                output[i] += d
        return output

    def diff():
        array = DifferenceArray(n)
        for start_index, end_index, d in ops:
            array.add(start_index, end_index, d)
        return array.materialize()

    assert naive() == diff()
    print(platform.python_version(), platform.system())
    print(
        f"SYNTHETIC: {data.accepted} rows; {n} days; {len(queries)} identical queries/batch adjustments"
    )
    for name, fn in (
        (
            "aggregation (including synthetic generation)",
            lambda: DailySales.ingest(synthetic_rows(days=730)),
        ),
        ("prefix build", lambda: PrefixSales(data.values)),
        ("range scan", scan),
        ("prefix query", prefix),
        ("naive batch adjustment", naive),
        ("difference array batch", diff),
    ):
        print(f"{name}: {timed(fn):.4f} ms median (5 runs)")
    print("All output equivalence assertions passed.")


if __name__ == "__main__":
    main()
