"""Companion string algorithm implementations and binary IP longest-prefix lookup."""

from collections import Counter
from ipaddress import IPv4Address, IPv4Network


def naive(text, pattern):
    return [
        i for i in range(len(text) - len(pattern) + 1) if text.startswith(pattern, i)
    ]


def prefix_function(pattern):
    pi = [0] * len(pattern)
    for i in range(1, len(pattern)):
        j = pi[i - 1]
        while j and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi


def kmp(text, pattern):
    if not pattern:
        return list(range(len(text) + 1))
    pi = prefix_function(pattern)
    j = 0
    out = []
    for i, ch in enumerate(text):
        while j and ch != pattern[j]:
            j = pi[j - 1]
        if ch == pattern[j]:
            j += 1
        if j == len(pattern):
            out.append(i - j + 1)
            j = pi[j - 1]
    return out


def string_hash(s, base=257, mod=1_000_000_007):
    acc = 0
    for ch in s:
        acc = (acc * base + ord(ch)) % mod
    return acc


def rabin_karp(text, pattern):
    m = len(pattern)
    if not m:
        return list(range(len(text) + 1))
    if m > len(text):
        return []
    base = 257
    mod = 1_000_000_007
    h = string_hash(pattern)
    rolling = string_hash(text[:m])
    high = pow(base, m - 1, mod)
    out = []
    for i in range(len(text) - m + 1):
        if h == rolling and text[i : i + m] == pattern:
            out.append(i)
        if i + m < len(text):
            rolling = ((rolling - ord(text[i]) * high) * base + ord(text[i + m])) % mod
    return out


def z_array(sequence):
    z = [0] * len(sequence)
    left_index = right_index = 0
    for i in range(1, len(sequence)):
        if i < right_index:
            z[i] = min(right_index - i, z[i - left_index])
        while i + z[i] < len(sequence) and sequence[z[i]] == sequence[i + z[i]]:
            z[i] += 1
        if i + z[i] > right_index:
            left_index, right_index = i, i + z[i]
    return z


def z_search(text, pattern):
    if not pattern:
        return list(range(len(text) + 1))
    combined = list(pattern) + [object()] + list(text)
    offset = len(pattern) + 1
    return [
        i - offset
        for i, z in enumerate(z_array(combined))
        if i >= offset and z >= len(pattern)
    ]


def longest_common_substring(a, b):
    best = end = 0
    prev = [0] * (len(b) + 1)
    for i, x in enumerate(a, 1):
        row = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                row[j] = prev[j - 1] + 1
                if row[j] > best:
                    best, end = row[j], i
        prev = row
    return a[end - best : end]


def longest_palindromic_substring(s):
    best = (0, 0)
    for i in range(len(s)):
        for left_index, right_index in ((i, i), (i, i + 1)):
            while (
                left_index >= 0
                and right_index < len(s)
                and s[left_index] == s[right_index]
            ):
                if right_index - left_index + 1 > best[1] - best[0]:
                    best = (left_index, right_index + 1)
                left_index -= 1
                right_index += 1
    return s[slice(*best)]


def anagrams(a, b):
    return Counter(a) == Counter(b)


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        row = [0]
        for j, y in enumerate(b, 1):
            row.append(prev[j - 1] + 1 if x == y else max(row[-1], prev[j]))
        prev = row
    return prev[-1]


def palindrome_partitions(s):
    def visit(start, path):
        if start == len(s):
            yield tuple(path)
            return
        for end in range(start + 1, len(s) + 1):
            piece = s[start:end]
            if piece == piece[::-1]:
                yield from visit(end, path + [piece])

    return list(visit(0, []))


def minimum_palindrome_partition(s):
    """Return (minimum cuts, one optimal tuple of palindromic pieces).

    Build pal[i][j] for inclusive intervals in increasing length order;
    then minimize piece count over prefixes, retaining a predecessor for
    reconstruction. Empty strings need zero cuts.
    """
    n = len(s)
    if not n:
        return 0, ()
    pal = [[False] * n for _ in range(n)]
    for start in range(n - 1, -1, -1):
        for end in range(start, n):
            pal[start][end] = s[start] == s[end] and (
                end - start < 2 or pal[start + 1][end - 1]
            )
    pieces = [0] + [n + 1] * n
    predecessor = [0] * (n + 1)
    for end in range(1, n + 1):
        for start in range(end):
            if pal[start][end - 1] and pieces[start] + 1 < pieces[end]:
                pieces[end] = pieces[start] + 1
                predecessor[end] = start

    partition = []
    end = n
    while end:
        start = predecessor[end]
        partition.append(s[start:end])
        end = start
    return pieces[n] - 1, tuple(reversed(partition))


class IPTrie:
    """IPv4 CIDR longest-prefix match; longest matching route wins."""

    def __init__(self):
        self.root = {}

    def insert(self, cidr, value):
        network = IPv4Network(cidr, strict=True)
        node = self.root
        bits = f"{int(network.network_address):032b}"[: network.prefixlen]
        for b in bits:
            node = node.setdefault(b, {})
        node["route"] = value

    def lookup(self, address):
        node = self.root
        best = node.get("route")
        for b in f"{int(IPv4Address(address)):032b}":
            if b not in node:
                break
            node = node[b]
            best = node.get("route", best)
        return best


if __name__ == "__main__":
    text = "bananana"
    pattern = "ana"
    for algorithm in (naive, kmp, rabin_karp, z_search):
        print(algorithm.__name__, algorithm(text, pattern))
    print("substring:", longest_common_substring("library", "librarian"))
    print("palindrome:", longest_palindromic_substring("cataloglevel"))
    print(
        "anagram:",
        anagrams("listen", "silent"),
        "LCS:",
        lcs("abcde", "ace"),
        "partitions:",
        palindrome_partitions("aab"),
    )
    print("Minimum cuts and optimal partition:", minimum_palindrome_partition("aab"))
    ip = IPTrie()
    ip.insert("0.0.0.0/0", "default")
    ip.insert("192.0.2.0/24", "documentation")
    print("IP:", ip.lookup("192.0.2.1"))
