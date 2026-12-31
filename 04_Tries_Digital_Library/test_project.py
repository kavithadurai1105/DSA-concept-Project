import random
import tempfile
import unittest
from pathlib import Path

import string_lab as s
from main import (
    Trie,
    baseline_prefix,
    build_index,
    load_texts,
    synthetic_corpus,
)


class Tests(unittest.TestCase):
    def test_insert_search(self):
        t = Trie()
        t.insert("Book")
        t.insert("book", 2)
        t.insert("bookcase")
        self.assertEqual(t.search("BOOK"), 3)
        self.assertEqual(t.search("boo"), 0)
        self.assertEqual(t.autocomplete("boo"), [("book", 3), ("bookcase", 1)])

    def test_prefix_equivalence(self):
        t, c = build_index(synthetic_corpus())
        for p in ("a", "read", "library", "x", ""):
            self.assertEqual(t.autocomplete(p), baseline_prefix(c, p))

    def test_case_normalization_and_limits(self):
        trie, counts = build_index(["Book", "BOOK", "bookcase", "Book"])
        self.assertEqual(counts, {"book": 3, "bookcase": 1})
        self.assertEqual(trie.autocomplete("BOO"), baseline_prefix(counts, "BOO"))
        self.assertEqual(trie.autocomplete("", 0), [])
        self.assertEqual(trie.spelling("book", limit=0), [])
        self.assertEqual(baseline_prefix(counts, "", 0), [])
        with self.assertRaises(ValueError):
            baseline_prefix(counts, "", -1)
        with self.assertRaises(ValueError):
            synthetic_corpus(-1)

    def test_spelling_against_full_scan(self):
        def edit_distance(a, b):
            prev = list(range(len(b) + 1))
            for i, ch in enumerate(a, 1):
                row = [i]
                for j, other in enumerate(b, 1):
                    row.append(
                        min(row[-1] + 1, prev[j] + 1, prev[j - 1] + (ch != other))
                    )
                prev = row
            return prev[-1]

        trie, counts = build_index(synthetic_corpus(500))
        for query in ("", "library", "libary", "novel", "ABC", "reading"):
            for threshold in (0, 1, 2, 3):
                candidates = [
                    (w, edit_distance(w, query.lower()), n) for w, n in counts.items()
                ]
                expected = sorted(
                    (x for x in candidates if x[1] <= threshold),
                    key=lambda x: (x[1], -x[2], x[0]),
                )
                self.assertEqual(trie.spelling(query, threshold, 1000), expected)

    def test_spell(self):
        t = Trie()
        for w, n in [("library", 5), ("libary", 1), ("librarian", 3)]:
            t.insert(w, n)
        self.assertEqual(t.spelling("libary", 1), [("libary", 0, 1), ("library", 1, 5)])
        self.assertEqual(t.spelling("zzz", 0), [])

    def test_load(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "book.txt"
            p.write_text("Book, BOOK! Reader's tale.")
            self.assertEqual(load_texts([p]), ["book", "book", "reader's", "tale"])

    def test_string_search(self):
        rng = random.Random(7)
        for _ in range(100):
            t = "".join(rng.choice("abc") for _ in range(40))
            p = "".join(rng.choice("abc") for _ in range(rng.randrange(10)))
            expected = s.naive(t, p)
            for f in (s.kmp, s.rabin_karp, s.z_search):
                self.assertEqual(f(t, p), expected)
        self.assertEqual(s.kmp("aaaa", "aa"), [0, 1, 2])
        self.assertEqual(s.z_search("a", "abc"), [])

    def test_companions(self):
        self.assertEqual(s.longest_common_substring("abcde", "xbcdy"), "bcd")
        self.assertEqual(s.longest_palindromic_substring("abac"), "aba")
        self.assertEqual(s.longest_palindromic_substring(""), "")
        self.assertTrue(s.anagrams("listen", "silent"))
        self.assertFalse(s.anagrams("abc", "ab"))
        self.assertEqual(s.lcs("abcde", "ace"), 3)
        self.assertEqual(
            set(s.palindrome_partitions("aab")), {("a", "a", "b"), ("aa", "b")}
        )

    def test_minimum_palindrome_partition(self):
        self.assertEqual(s.minimum_palindrome_partition(""), (0, ()))
        self.assertEqual(s.minimum_palindrome_partition("level"), (0, ("level",)))
        self.assertEqual(s.minimum_palindrome_partition("aab"), (1, ("aa", "b")))
        self.assertEqual(s.minimum_palindrome_partition("abc"), (2, ("a", "b", "c")))
        # Enumerate all partitions only for short inputs as a correctness oracle.
        for size in range(8):
            for bits in range(2**size):
                word = "".join("ab"[(bits >> i) & 1] for i in range(size))
                cuts, pieces = s.minimum_palindrome_partition(word)
                self.assertEqual("".join(pieces), word)
                self.assertTrue(all(p == p[::-1] for p in pieces))
                expected = min(len(p) for p in s.palindrome_partitions(word))
                self.assertEqual(cuts, max(0, expected - 1))
                self.assertEqual(len(pieces), expected)

    def test_ip(self):
        t = s.IPTrie()
        t.insert("0.0.0.0/0", "default")
        t.insert("192.0.2.0/24", "A")
        t.insert("192.0.2.128/25", "B")
        self.assertEqual(t.lookup("192.0.2.150"), "B")
        self.assertEqual(t.lookup("192.0.2.100"), "A")
        self.assertEqual(t.lookup("203.0.113.8"), "default")


if __name__ == "__main__":
    unittest.main()
