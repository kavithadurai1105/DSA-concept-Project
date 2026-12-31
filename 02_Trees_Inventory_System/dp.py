"""Companion allocation / counting DP techniques; bounded standalone implementations."""

from functools import cache


@cache
def fibonacci_memo(n: int) -> int:
    if n < 0:
        raise ValueError("negative n")
    return n if n < 2 else fibonacci_memo(n - 1) + fibonacci_memo(n - 2)


def fibonacci_tab(n: int) -> int:
    if n < 0:
        raise ValueError("negative n")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def knapsack(
    items: list[tuple[int, int]], capacity: int, unbounded: bool = False
) -> int:
    if capacity < 0 or any(w <= 0 or v < 0 for w, v in items):
        raise ValueError("invalid capacity/items")
    dp = [0] * (capacity + 1)
    for weight, value in items:
        order = (
            range(weight, capacity + 1)
            if unbounded
            else range(capacity, weight - 1, -1)
        )
        for c in order:
            dp[c] = max(dp[c], dp[c - weight] + value)
    return dp[-1]


def coin_change(coins: list[int], amount: int) -> tuple[int | None, int]:
    """Returns minimum coins and combinations (order independent); unlimited supply."""
    if amount < 0 or any(c <= 0 for c in coins):
        raise ValueError("invalid input")
    coins = sorted(set(coins))
    mins, ways = [amount + 1] * (amount + 1), [0] * (amount + 1)
    mins[0], ways[0] = 0, 1
    for c in coins:
        for a in range(c, amount + 1):
            mins[a] = min(mins[a], mins[a - c] + 1)
            ways[a] += ways[a - c]
    return (None if mins[-1] > amount else mins[-1], ways[-1])


def subset_sum(numbers: list[int], target: int) -> bool:
    """Bitset: bit i indicates reachable sum i, each item included at most once."""
    if target < 0 or any(x < 0 for x in numbers):
        raise ValueError("negative value")
    mask = (1 << (target + 1)) - 1
    bits = 1
    for x in numbers:
        if x <= target:
            bits |= (bits << x) & mask
    return bool(bits & (1 << target))


def equal_partition(numbers: list[int]) -> bool:
    if any(x < 0 for x in numbers):
        raise ValueError("negative value")
    total = sum(numbers)
    return total % 2 == 0 and subset_sum(numbers, total // 2)


def matrix_chain(dims: list[int]) -> int:
    if len(dims) < 2 or any(d <= 0 for d in dims):
        raise ValueError("invalid dimensions")
    n = len(dims) - 1
    costs = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            costs[i][j] = min(
                costs[i][k] + costs[k + 1][j] + dims[i] * dims[k + 1] * dims[j + 1]
                for k in range(i, j)
            )
    return costs[0][-1]
