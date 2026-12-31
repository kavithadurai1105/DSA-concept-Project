from collections import deque
from statistics import median
from time import perf_counter


def consume(factory, n):
    queue = factory(range(n))
    start = perf_counter()
    total = 0
    if isinstance(queue, list):
        while queue:
            total += queue.pop(0)
    else:
        while queue:
            total += queue.popleft()
    return total, perf_counter() - start


if __name__ == "__main__":
    print("Repeated FIFO removal; median of five identical workloads")
    for n in (1000, 10000, 30000):
        a = [consume(list, n) for _ in range(5)]
        b = [consume(deque, n) for _ in range(5)]
        assert all(i[0] == j[0] == n * (n - 1) // 2 for i, j in zip(a, b, strict=True))
        print(
            f"{n} records: list.pop(0)={median(x[1] for x in a):.6f}s deque.popleft={median(x[1] for x in b):.6f}s"
        )
