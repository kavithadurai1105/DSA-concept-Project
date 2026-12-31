"""Compare equivalent next-higher queries on descending synthetic balance data."""

from decimal import Decimal
from statistics import median
from time import perf_counter

from main import next_threshold, next_threshold_scan


def duration(fn, values):
    times = []
    for _ in range(3):
        start = perf_counter()
        fn(values)
        times.append(perf_counter() - start)
    return median(times) * 1000


if __name__ == "__main__":
    print("Descending synthetic daily balances; median of three runs, milliseconds.")
    print("n,scan_ms,stack_ms")
    for n in (250, 1000, 2500):
        values = [Decimal(i) for i in range(n, 0, -1)]
        assert next_threshold_scan(values) == next_threshold(values)
        print(
            f"{n},{duration(next_threshold_scan, values):.3f},{duration(next_threshold, values):.3f}"
        )
