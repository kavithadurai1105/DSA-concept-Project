"""Airport ground-service scheduling simulation, not live operational software."""

from __future__ import annotations

import argparse
import csv
import heapq
import random
from collections import Counter, deque
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import count
from pathlib import Path


class CircularQueue:
    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.data = [None] * capacity
        self.head = self.length = 0

    def enqueue(self, value):
        if self.length == len(self.data):
            raise OverflowError("queue full")
        self.data[(self.head + self.length) % len(self.data)] = value
        self.length += 1

    def dequeue(self):
        if not self.length:
            raise IndexError("queue empty")
        result = self.data[self.head]
        self.data[self.head] = None
        self.head = (self.head + 1) % len(self.data)
        self.length -= 1
        return result


@dataclass(frozen=True, slots=True)
class Task:
    id: str
    arrival: int
    duration: int
    priority: int


def simulate(tasks: Iterable[Task], strategy: str = "priority", crews: int = 2) -> dict:
    """Nonpreemptive dispatch with releases; stable tie-breaking."""
    tasks = sorted(tasks, key=lambda t: t.arrival)
    if crews < 1 or strategy not in ("fifo", "priority"):
        raise ValueError("invalid crews or strategy")
    if any(t.arrival < 0 or t.duration <= 0 for t in tasks):
        raise ValueError("invalid time")
    if any(not t.id or not 1 <= t.priority <= 5 for t in tasks):
        raise ValueError("task ID must be nonempty and priority must be 1–5")
    if len({t.id for t in tasks}) != len(tasks):
        raise ValueError("duplicate task ID")
    availability = [(0, i) for i in range(crews)]
    heapq.heapify(availability)
    pending = []
    fifo = deque()
    records = []
    i = 0
    current_time = 0
    while i < len(tasks) or pending or fifo:
        available_at, crew = heapq.heappop(availability)
        # Idle crews may retain an earlier availability than the current event.
        free = max(available_at, current_time)
        if not (pending or fifo) and i < len(tasks):
            free = max(free, tasks[i].arrival)
        current_time = free
        while i < len(tasks) and tasks[i].arrival <= free:
            if strategy == "fifo":
                fifo.append(tasks[i])
            else:
                heapq.heappush(pending, (tasks[i].priority, i, tasks[i]))
            i += 1
        task = fifo.popleft() if strategy == "fifo" else heapq.heappop(pending)[2]
        end = free + task.duration
        records.append((task.id, crew, free, end, free - task.arrival))
        heapq.heappush(availability, (end, crew))
    waits = [r[-1] for r in records]
    urgent = {task.id for task in tasks if task.priority == 1}
    urgent_waits = [r[-1] for r in records if r[0] in urgent]
    return {
        "tasks": len(records),
        "mean_wait": sum(waits) / len(waits) if waits else 0,
        "max_wait": max(waits, default=0),
        "urgent_mean_wait": sum(urgent_waits) / len(urgent_waits)
        if urgent_waits
        else 0,
        "finish": max((r[3] for r in records), default=0),
        "schedule": records,
    }


def synthetic_tasks(n=200, seed=42):
    if n < 0:
        raise ValueError("task count must be nonnegative")
    rng = random.Random(seed)
    return [
        Task(f"T{i:04}", rng.randrange(720), rng.randint(5, 40), rng.randint(1, 5))
        for i in range(n)
    ]


def hhmm_to_minutes(value: str) -> int:
    parsed = float(value)
    if not parsed.is_integer():
        raise ValueError("invalid HHMM")
    number = int(parsed)
    h, m = divmod(number, 100)
    if (h, m) == (24, 0):
        return 1440
    if not (0 <= h <= 23 and 0 <= m < 60):
        raise ValueError("invalid HHMM")
    return 60 * h + m


def load_bts(path: Path, airport: str, date: str, seed=42):
    """One airport/service date, scheduled arrival; ground work is simulated."""
    rng = random.Random(seed)
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required = {"FL_DATE", "DEST", "CRS_ARR_TIME"}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(
                "BTS CSV must contain FL_DATE, DEST, CRS_ARR_TIME (uppercase)"
            )
        tasks = []
        for idx, row in enumerate(reader):
            if any(row[key] is None for key in required):
                raise ValueError(f"Missing CSV field at line {reader.line_num}")
            if row["DEST"] != airport or row["FL_DATE"] != date:
                continue
            try:
                cancelled = float(row.get("CANCELLED") or 0)
                if cancelled not in (0, 1):
                    raise ValueError("invalid cancellation flag")
                if cancelled or not row["CRS_ARR_TIME"].strip():
                    continue
                arrival = hhmm_to_minutes(row["CRS_ARR_TIME"])
            except ValueError as exc:
                raise ValueError(
                    f"Invalid flight data at CSV line {reader.line_num}: {exc}"
                ) from exc
            tasks.append(
                Task(f"BTS-{idx}", arrival, rng.randint(5, 40), rng.randint(1, 5))
            )
        if not tasks:
            raise ValueError("no matching airport/date rows")
        return tasks


def breadth_first(graph, source):
    seen, queue, trace = {source}, deque([source]), []
    while queue:
        node = queue.popleft()
        trace.append(node)
        for neighbor in graph.get(node, ()):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)
    return trace


def activity_selection(intervals):
    chosen, end = [], float("-inf")
    for start, finish in sorted(intervals, key=lambda p: p[1]):
        if finish < start:
            raise ValueError("invalid interval")
        if start >= end:
            chosen.append((start, finish))
            end = finish
    return chosen


def fractional_knapsack(items, capacity):
    items = list(items)
    if capacity < 0 or any(w <= 0 or v < 0 for w, v in items):
        raise ValueError("invalid weight, value or capacity")
    value = 0.0
    for w, v in sorted(items, key=lambda a: a[1] / a[0], reverse=True):
        used = min(w, capacity)
        value += used * v / w
        capacity -= used
    return value


def deadline_jobs(jobs):
    """Each job is (name, unit-duration deadline, profit)."""
    jobs = list(jobs)
    if any(d < 0 or p < 0 for _, d, p in jobs):
        raise ValueError("invalid deadline or profit")
    slots = [None] * min(len(jobs), max((d for _, d, _ in jobs), default=0))
    for name, deadline, profit in sorted(jobs, key=lambda j: j[2], reverse=True):
        for slot in range(min(deadline, len(slots)) - 1, -1, -1):
            if slots[slot] is None:
                slots[slot] = (name, profit)
                break
    return [x for x in slots if x is not None]


def minimum_platforms(intervals):
    """Half-open intervals: a platform can be reused at exact departure."""
    ends, peak = [], 0
    for start, finish in sorted(intervals):
        if finish < start:
            raise ValueError("invalid interval")
        if start == finish:
            continue
        while ends and ends[0] <= start:
            heapq.heappop(ends)
        heapq.heappush(ends, finish)
        peak = max(peak, len(ends))
    return peak


def huffman_codes(text: str):
    tie = count()
    heap = [(weight, next(tie), char) for char, weight in Counter(text).items()]
    heapq.heapify(heap)
    if not heap:
        return {}
    while len(heap) > 1:
        a, _, left = heapq.heappop(heap)
        b, _, right = heapq.heappop(heap)
        heapq.heappush(heap, (a + b, next(tie), (left, right)))
    codes = {}

    def visit(node, prefix):
        if isinstance(node, str):
            codes[node] = prefix or "0"
        else:
            visit(node[0], prefix + "0")
            visit(node[1], prefix + "1")

    visit(heap[0][2], "")
    return codes


def greedy_coins(coins, amount):
    coins = list(coins)
    if amount < 0 or any(c <= 0 for c in coins):
        raise ValueError("invalid amount or coin")
    ans = 0
    for coin in sorted(coins, reverse=True):
        take, amount = divmod(amount, coin)
        ans += take
    return ans if amount == 0 else None


def optimal_coins(coins, amount):
    coins = list(coins)
    if amount < 0 or any(c <= 0 for c in coins):
        raise ValueError("invalid amount or coin")
    dp = [0] + [amount + 1] * amount
    for value in range(1, amount + 1):
        for coin in coins:
            if 0 < coin <= value:
                dp[value] = min(dp[value], 1 + dp[value - coin])
    return dp[amount] if dp[amount] <= amount else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--airport", default="ATL")
    parser.add_argument("--date", default="2025-01-01")
    parser.add_argument("--crews", type=int, default=2)
    args = parser.parse_args()
    tasks = (
        load_bts(args.csv, args.airport, args.date) if args.csv else synthetic_tasks()
    )
    print(
        "Data:",
        "CSV scheduled arrivals; simulated task durations/priorities"
        if args.csv
        else "Synthetic arrival/task data",
    )
    for method in ("fifo", "priority"):
        result = simulate(tasks, method, args.crews)
        print(method, {k: round(v, 2) for k, v in result.items() if k != "schedule"})
    print(
        "Greedy vs DP coin example:",
        greedy_coins([1, 3, 4], 6),
        optimal_coins([1, 3, 4], 6),
    )


if __name__ == "__main__":
    main()
