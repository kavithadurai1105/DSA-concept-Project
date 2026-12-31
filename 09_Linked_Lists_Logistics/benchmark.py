"""Compare insertion at a known cursor in a list and a linked route."""
from time import perf_counter
from statistics import median
from main import LinkedRoute, Stop, generate_stops


def trial(n, linked):
    data = generate_stops(n)
    insertions = [Stop(1, f"X{i}") for i in range(2000)]
    # Exclude setup: both have known cursor, no search.
    if linked:
        route = LinkedRoute(data)
        cursor = route.head
        start = perf_counter()
        for s in insertions:
            cursor = route.insert_after_known(cursor, s)
        elapsed = perf_counter()-start
        assert list(route) == data[:1]+insertions+data[1:]
    else:
        route = list(data)
        cursor = 0
        start = perf_counter()
        for s in insertions:
            cursor += 1
            route.insert(cursor,s)
        elapsed = perf_counter()-start
        assert route == data[:1]+insertions+data[1:]
    return elapsed*1000


if __name__ == "__main__":
    print("2000 insertions after a maintained cursor; setup excluded; median of 3 runs (ms)")
    print("n,list_ms,linked_ms")
    for n in (1000,10000,50000):
        print(f"{n},{median(trial(n,False) for _ in range(3)):.3f},{median(trial(n,True) for _ in range(3)):.3f}")
