from statistics import median
from time import perf_counter_ns


def timed(fn, runs=5):
    values = []
    for _ in range(runs):
        start = perf_counter_ns()
        fn()
        values.append((perf_counter_ns() - start) / 1_000_000)
    return median(values)
