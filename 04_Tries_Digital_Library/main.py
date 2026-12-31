"""Digital library term autocomplete and spelling search over public or synthetic text."""

from __future__ import annotations

import argparse
import random
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


def tokenize(text: str):
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())


@dataclass
class Node:
    children: dict[str, Node] = field(default_factory=dict)
    frequency: int = 0


class Trie:
    def __init__(self):
        self.root = Node()

    def insert(self, word: str, count: int = 1):
        if not word or count <= 0:
            raise ValueError("word and positive count required")
        node = self.root
        for ch in word.lower():
            node = node.children.setdefault(ch, Node())
        node.frequency += count

    def _node(self, text):
        node = self.root
        for ch in text.lower():
            node = node.children.get(ch)
            if node is None:
                break
        return node

    def search(self, word):
        node = self._node(word)
        return node.frequency if node else 0

    def autocomplete(self, prefix, limit=5):
        if limit < 0:
            raise ValueError("invalid limit")
        if limit == 0:
            return []
        node = self._node(prefix)
        if node is None:
            return []
        words = []
        stack = [(prefix.lower(), node)]
        while stack:
            word, n = stack.pop()
            if n.frequency:
                words.append((word, n.frequency))
            stack.extend((word + ch, child) for ch, child in n.children.items())
        return sorted(words, key=lambda x: (-x[1], x[0]))[:limit]

    def spelling(self, query, distance=2, limit=5):
        """Levenshtein dynamic programming row per prefix; prune distant branches."""
        if distance < 0 or limit < 0:
            raise ValueError("invalid distance/limit")
        if limit == 0:
            return []
        query = query.lower()
        out = []
        stack = [("", self.root, list(range(len(query) + 1)))]
        while stack:
            prefix, node, row = stack.pop()
            if node.frequency and row[-1] <= distance:
                out.append((prefix, row[-1], node.frequency))
            for ch, child in node.children.items():
                new = [row[0] + 1]
                for i, q in enumerate(query, 1):
                    new.append(min(new[i - 1] + 1, row[i] + 1, row[i - 1] + (ch != q)))
                if min(new) <= distance:
                    stack.append((prefix + ch, child, new))
        return sorted(out, key=lambda x: (x[1], -x[2], x[0]))[:limit]


def build_index(words):
    # Both index and baseline must use the same canonical token keys.
    frequencies = Counter(word.lower() for word in words)
    trie = Trie()
    for word, n in frequencies.items():
        trie.insert(word, n)
    return trie, frequencies


def baseline_prefix(frequencies, prefix, limit=5):
    if limit < 0:
        raise ValueError("invalid limit")
    if limit == 0:
        return []
    prefix = prefix.lower()
    return sorted(
        ((w, n) for w, n in frequencies.items() if w.startswith(prefix)),
        key=lambda item: (-item[1], item[0]),
    )[:limit]


def synthetic_corpus(n=20000, seed=42):
    """Clearly fictional generated book-catalog tokens, not actual reader logs."""
    if n < 0:
        raise ValueError("nonnegative corpus size required")
    rng = random.Random(seed)
    categories = [
        "history",
        "science",
        "fiction",
        "travel",
        "poetry",
        "technology",
        "learning",
        "nature",
    ]
    roots = [
        "archive",
        "library",
        "chapter",
        "document",
        "catalog",
        "book",
        "story",
        "reader",
        "reading",
    ]
    suffixes = ["", "s", "ing", "ed", "er", "ers", "ary", "al", "ology"]
    vocab = (
        roots
        + categories
        + [a + b for a in categories for b in roots]
        + [a + b for a in roots for b in suffixes]
    )
    return [rng.choice(vocab) for _ in range(n)]


def load_texts(paths):
    words = []
    for path in paths:
        words.extend(tokenize(path.read_text(encoding="utf-8-sig")))
    return words


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--text",
        type=Path,
        action="append",
        help="Local UTF-8 public-domain plain text; repeat to add books",
    )
    parser.add_argument("--prefix", default="read")
    parser.add_argument("--spell", default="libary")
    args = parser.parse_args()
    words = load_texts(args.text) if args.text else synthetic_corpus()
    trie, counts = build_index(words)
    print(
        f"Corpus={'local text' if args.text else 'synthetic'}; tokens={len(words)}; unique={len(counts)}"
    )
    print("Autocomplete:", trie.autocomplete(args.prefix))
    print("Spelling:", trie.spelling(args.spell))
    assert trie.autocomplete(args.prefix) == baseline_prefix(counts, args.prefix)


if __name__ == "__main__":
    main()
