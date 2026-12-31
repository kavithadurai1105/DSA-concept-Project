"""Companion bit-manipulation demonstrations. Nonnegative masks unless stated."""


def truth_table():
    return [(a, b, a & b, a | b, a ^ b, 1 - a) for a in (0, 1) for b in (0, 1)]


def power_of_two(n):
    return n > 0 and n & (n - 1) == 0


def count_bits(n):
    if n < 0:
        raise ValueError("nonnegative required")
    result = 0
    while n:
        n &= n - 1
        result += 1
    return result


def subsets(items):
    return [
        [x for i, x in enumerate(items) if mask & (1 << i)]
        for mask in range(1 << len(items))
    ]


def get_bit(n, i):
    return (n >> i) & 1


def set_bit(n, i):
    return n | (1 << i)


def clear_bit(n, i):
    return n & ~(1 << i)


def toggle_bit(n, i):
    return n ^ (1 << i)


def parity(n):
    return n & 1


def double(n):
    return n << 1


def halve(n):
    return n >> 1


def xor_single(items):
    result = 0
    for value in items:
        result ^= value
    return result


def xor_swap(a, b):
    a ^= b
    b ^= a
    a ^= b
    return a, b


if __name__ == "__main__":
    print("a b AND OR XOR NOT-a:", truth_table())
    print("mask bits:", count_bits(13), "subsets:", subsets(["A", "B"]))
    print(
        "set/clear/toggle/get:",
        set_bit(8, 0),
        clear_bit(9, 0),
        toggle_bit(8, 3),
        get_bit(8, 3),
    )
    print(
        "parity/shifts:",
        parity(9),
        double(9),
        halve(9),
        "single:",
        xor_single([2, 3, 2]),
        "swap:",
        xor_swap(4, 7),
    )
