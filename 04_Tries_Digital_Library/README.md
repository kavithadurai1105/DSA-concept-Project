# Digital Library Search Engine

An index for library text terms and catalog-style suggestions. The goal is to provide exact term frequencies, ranked prefix autocomplete and spelling candidates without scanning the entire vocabulary for each prefix. This is a search prototype, not a hosted digital library, a full-text ranking engine or an AI language model.

## Dataset and reproduction

Python 3.10+ and only the standard library.

- Default: **synthetic**, seed 42, 20,000 generated catalog-like tokens; no user data or real library statistics. The benchmark uses a separate deterministic generated vocabulary of random 9-character strings to examine scale without depending on book size.
- Real-data option: [Project Gutenberg's offline catalog](https://www.gutenberg.org/ebooks/offline_catalogs) and public-domain plain-text editions, for example Jane Austen's [Pride and Prejudice, ebook 1342](https://www.gutenberg.org/ebooks/1342), original work published 1813. Download the Plain Text UTF-8 file and save as `book.txt`; verify public-domain status in your jurisdiction. Only code and synthetic generator are committed. Real text is **not** bundled; timing measurements use the synthetic vocabulary only. A separate public-domain ingestion and search run on Lewis Carroll’s [Alice’s Adventures in Wonderland, ebook 11](https://www.gutenberg.org/ebooks/11), originally published in 1865, is reported below.

Input format: UTF-8 plain text, one or multiple files; English letters and optionally internal apostrophes are normalized to lowercase tokens. Frequency = count of that exact normalized token across the input files. Metadata, boilerplate and stop words are not automatically filtered. Output prefix matches are ordered by decreasing frequency then alphabetical order. Spelling candidates are sorted by edit distance, decreasing frequency, then alphabetical order.

```bash
python main.py
python main.py --text book.txt --prefix lov --spell lvoe
python main.py --text book1.txt --text book2.txt --prefix read
python -m unittest -v
python benchmark.py
python string_lab.py
```

Default run observed:

```text
Corpus=synthetic; tokens=20000; unique=161
Autocomplete: [('reader', 223), ('reading', 214), ('readingal', 145), ('readinger', 141), ('readering', 133)]
Spelling: [('library', 1, 225), ('librarys', 2, 124)]
```

Synthetic terms are intentionally mechanical rather than a dictionary of valid English words.

Actual real-corpus ingestion check: downloaded the Gutenberg [UTF-8 plain text](https://www.gutenberg.org/cache/epub/11/pg11.txt) (174,311 bytes; SHA-256 `01b38ea4c710a84bc18d0bd41271a5a1a92b94e97b2812f4dece97d4a694725e`) to a temporary file, then ran:

```bash
python main.py --text alice.txt --prefix won --spell alce
```

Observed 30,478 tokens and 3,000 distinct terms, including unfiltered Gutenberg boilerplate. Prefix results were `won` (26), `wonder` (18), `wondering` (7), `wonderland` (7) and `wonderful` (2); the highest-ranked spelling suggestion was `alice` (edit distance 1, frequency 399). The counts depend on the exact edition and tokenizer. The source file is not included in this repository.

## Explain → implement → analyze

1. Normalize input and count terms. Build a character trie with a frequency at each terminal node.
2. Insertion and exact lookup follow a path: O(L) time for word length L, assuming expected constant-time child dictionaries. Index memory O(S) for S total distinct characters stored, at a higher per-character cost than a simple dictionary.
3. Prefix lookup follows P prefix characters then traverses matching descendants and sorts M matching terms, approximately O(P + descendant traversal + M log M), with string-copy costs. A baseline dictionary scan tests all U terms, including nonmatches. A trie advantage is greatest for selective queries and repeated lookups.
4. Spell checking propagates the Levenshtein DP row down trie branches (insertion, deletion, substitution). Pruning when the row minimum exceeds the threshold avoids impossible branches. Worst case visits all nodes at O(query length × nodes) time, plus sorting candidates. A transposition is two edits, not one.
5. `string_lab.py` distinguishes a prefix index from substring matching. Naive matching O(nm), KMP and Z O(n+m), Rabin–Karp expected O(n+m) but worst O(nm) because equal hashes require verification. Demonstrates rolling string hash, longest common substring and LCS (subsequence; both O(nm) time, O(m) DP row), longest palindromic substring (center expansion O(n²) time), anagrams (counts), and palindrome partition enumeration (exponential output). The accompanying `minimum_palindrome_partition` uses dynamic programming: precompute palindromic intervals in O(n²) time and space, minimize the number of pieces for each prefix (O(n²) time), and backtrack through predecessor indices to reconstruct an optimal partition. For nonempty strings, minimum cuts = minimum pieces − 1; empty strings need zero cuts. Reconstruction is O(n) time including output. Unlike enumeration, this computes just one optimal solution.
6. IPTrie demonstrates binary IPv4 longest-prefix matching in a separate small routing fixture. Lookup walks at most 32 bits; defaults and more-specific prefixes are supported. It does not model live networking or routing protocols.

## Evidence

Eight unittest cases exercise exact/prefix/spelling lookups, text ingestion, randomized algorithm equivalence for all substring matchers including overlapping and empty patterns, companion DP/strings, minimum-cut palindrome partitioning checked against exhaustive short binary strings, and longest-prefix IP routing. [Measured timings](benchmark_results.txt) are from actual runs using Python 3.12 on the development environment. Prefix benchmark compares identical 150 queries with matching outputs; trie build time is reported separately. The substring benchmark verifies equal matches and reports median of three passes. Pure-Python algorithms can be slower than CPython's native operations despite their asymptotic bounds. Figures vary by hardware and workload; no claims about production latency.

## Interview guide

- Why not just use a hash table? Exact lookup is efficient with either, but a trie enumerates vocabulary branches with a prefix instead of scanning all keys.
- Why compare candidates on hash equality? Different strings can collide.
- Why use DP for minimum palindrome cuts? Reuse palindrome-interval checks and optimal prefix partitions; enumerating every partition can require exponentially many outputs.
- Why are substring and subsequence distinct? Substring is contiguous; subsequence preserves order but may skip characters.
- What goes wrong at scale? Memory per trie node, broad prefixes, unbounded spell search and exponential palindrome partitions. Production choices include compact/radix tries, caching top completions, bounded candidate heaps, incremental indexing and language-aware tokenization.
- Limitations: ASCII-focused tokenizer; no fuzzy transposition, stemming, multilingual normalization, phrase/document relevance, incremental persistence or real-world traffic measurement.
