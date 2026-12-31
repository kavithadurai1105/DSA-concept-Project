"""Independent array algorithms; indexing is zero-based and ranges half-open."""

from bisect import bisect_left
from collections.abc import Callable, Sequence
from math import isqrt


def linear_search(a: Sequence[int], target: int) -> int:
    return next((i for i, x in enumerate(a) if x == target), -1)


def binary_search(
    a: Sequence[int], target: int, lo: int = 0, hi: int | None = None
) -> int:
    """First matching index in sorted input."""
    hi = len(a) if hi is None else hi
    if not 0 <= lo <= hi <= len(a):
        raise IndexError("invalid half-open search interval")
    stop = hi
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo < stop and a[lo] == target else -1


def binary_recursive(
    a: Sequence[int], target: int, lo: int = 0, hi: int | None = None
) -> int:
    hi = len(a) if hi is None else hi
    if not 0 <= lo <= hi <= len(a):
        raise IndexError("invalid half-open search interval")
    stop = hi

    def lower(left: int, right: int) -> int:
        if left >= right:
            return left
        mid = (left + right) // 2
        return lower(mid + 1, right) if a[mid] < target else lower(left, mid)

    index = lower(lo, hi)
    return index if index < stop and a[index] == target else -1


def binary_on_answer(lo: int, hi: int, feasible: Callable[[int], bool]) -> int:
    """Find smallest feasible integer in inclusive bracket (monotone false->true)."""
    if lo > hi or not feasible(hi):
        raise ValueError("no feasible candidate in bracket")
    while lo < hi:
        mid = (lo + hi) // 2
        if feasible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def rotated_search(a: Sequence[int], target: int) -> int:
    """Search rotated sorted array, including duplicate values."""
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == target:
            return mid
        if a[lo] == a[mid] == a[hi]:
            lo += 1
            hi -= 1
        elif a[lo] <= a[mid]:
            if a[lo] <= target < a[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        elif a[mid] < target <= a[hi]:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def ternary_search(a: Sequence[int], target: int) -> int:
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        m1, m2 = lo + (hi - lo) // 3, hi - (hi - lo) // 3
        if a[m1] == target:
            return m1
        if a[m2] == target:
            return m2
        if target < a[m1]:
            hi = m1 - 1
        elif target > a[m2]:
            lo = m2 + 1
        else:
            lo, hi = m1 + 1, m2 - 1
    return -1


def exponential_search(a: Sequence[int], target: int) -> int:
    if not a:
        return -1
    if a[0] == target:
        return 0
    bound = 1
    while bound < len(a) and a[bound] < target:
        bound *= 2
    return binary_search(a, target, bound // 2, min(bound + 1, len(a)))


def two_sum_sorted(a: Sequence[int], target: int) -> tuple[int, int] | None:
    left_pointer, right_pointer = 0, len(a) - 1
    while left_pointer < right_pointer:
        total = a[left_pointer] + a[right_pointer]
        if total == target:
            return left_pointer, right_pointer
        if total < target:
            left_pointer += 1
        else:
            right_pointer -= 1
    return None


def sliding_max_sum(a: Sequence[int], k: int) -> tuple[int, int]:
    if not 1 <= k <= len(a):
        raise ValueError("window exceeds number of days")
    total = best = sum(a[:k])
    start = 0
    for i in range(k, len(a)):
        total += a[i] - a[i - k]
        if total > best:
            best, start = total, i - k + 1
    return start, best


def kadane(a: Sequence[int]) -> tuple[int, int, int]:
    if not a:
        raise ValueError("empty array")
    best = cur = a[0]
    start = left = 0
    right = 1
    for i in range(1, len(a)):
        x = a[i]
        if cur + x < x:
            cur, start = x, i
        else:
            cur += x
        if cur > best:
            best, left, right = cur, start, i + 1
    return left, right, best


def rotate(a: Sequence[int], k: int) -> list[int]:
    if not a:
        return []
    k %= len(a)
    return list(a[-k:]) + list(a[:-k]) if k else list(a)


def transpose(matrix: Sequence[Sequence[int]]) -> list[list[int]]:
    if not matrix:
        return []
    if any(len(row) != len(matrix[0]) for row in matrix):
        raise ValueError("ragged matrix")
    return [list(col) for col in zip(*matrix, strict=True)]


def rotate_matrix(matrix: Sequence[Sequence[int]]) -> list[list[int]]:
    """Clockwise quarter turn, also supports non-square matrices."""
    return [row[::-1] for row in transpose(matrix)]


def bubble_sort(a):
    a = list(a)
    for hi in range(len(a) - 1, 0, -1):
        changed = False
        for j in range(hi):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                changed = True
        if not changed:
            break
    return a


def selection_sort(a):
    a = list(a)
    for i in range(len(a)):
        m = min(range(i, len(a)), key=a.__getitem__)
        a[i], a[m] = a[m], a[i]
    return a


def insertion_sort(a):
    a = list(a)
    for i in range(1, len(a)):
        x, j = a[i], i - 1
        while j >= 0 and a[j] > x:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
    return a


def merge_sort(a):
    if len(a) < 2:
        return list(a)
    mid = len(a) // 2
    left, right = merge_sort(a[:mid]), merge_sort(a[mid:])
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    return out + left[i:] + right[j:]


def partition(a, lo, hi):
    pivot = a[(lo + hi) // 2]
    lt, i, gt = lo, lo, hi
    while i <= gt:
        if a[i] < pivot:
            a[i], a[lt] = a[lt], a[i]
            i += 1
            lt += 1
        elif a[i] > pivot:
            a[i], a[gt] = a[gt], a[i]
            gt -= 1
        else:
            i += 1
    return lt, gt


def quicksort(a):
    a = list(a)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo < hi:
            lt, gt = partition(a, lo, hi)
            stack.extend(((lo, lt - 1), (gt + 1, hi)))
    return a


def quickselect(a, k):
    if not 0 <= k < len(a):
        raise IndexError(k)
    a = list(a)
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        lt, gt = partition(a, lo, hi)
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k]
    raise AssertionError("unreachable")


def heap_sort(a):
    a = list(a)

    def sift(i, n):
        while 2 * i + 1 < n:
            j = 2 * i + 1
            if j + 1 < n and a[j + 1] > a[j]:
                j += 1
            if a[i] >= a[j]:
                break
            a[i], a[j] = a[j], a[i]
            i = j

    for i in range(len(a) // 2 - 1, -1, -1):
        sift(i, len(a))
    for n in range(len(a) - 1, 0, -1):
        a[0], a[n] = a[n], a[0]
        sift(0, n)
    return a


def counting_sort(a, max_span=1_000_000):
    if not a:
        return []
    lo, hi = min(a), max(a)
    if hi - lo + 1 > max_span:
        raise ValueError("value span too wide for counting sort")
    count = [0] * (hi - lo + 1)
    for x in a:
        count[x - lo] += 1
    return [i + lo for i, n in enumerate(count) for _ in range(n)]


def radix_sort(a):
    if not a:
        return []
    lo = min(a)
    values = [x - lo for x in a]
    exp = 1
    maximum = max(values)
    while maximum // exp:
        buckets = [[] for _ in range(10)]
        for x in values:
            buckets[(x // exp) % 10].append(x)
        values = [x for b in buckets for x in b]
        exp *= 10
    return [x + lo for x in values]


def bucket_sort(a):
    if not a:
        return []
    lo, hi = min(a), max(a)
    if lo == hi:
        return list(a)
    n = max(1, isqrt(len(a)))
    buckets = [[] for _ in range(n)]
    for x in a:
        buckets[min(n - 1, (x - lo) * n // (hi - lo + 1))].append(x)
    return [x for b in buckets for x in insertion_sort(b)]


def lis_length(a):
    """Patience-style tails array; replace first >= x for strict subsequence."""
    tails = []
    for x in a:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)
