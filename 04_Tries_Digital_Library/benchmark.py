"""Compare prefix and pattern queries on the same generated data; index build separate."""
import random
import statistics
import time
import string
from main import build_index,baseline_prefix
from string_lab import naive,kmp,rabin_karp,z_search

def timed(f, repetitions=3):
    samples=[]
    for _ in range(repetitions):
        start=time.perf_counter(); f();samples.append(time.perf_counter()-start)
    return statistics.median(samples)

def run():
    rng=random.Random(42)
    for n in (1000,10000,30000):
        words=["".join(rng.choices(string.ascii_lowercase,k=9)) for _ in range(n)]
        start=time.perf_counter();trie,counts=build_index(words);build=time.perf_counter()-start
        queries=[w[:3] for w in words[:150]]
        assert [trie.autocomplete(p) for p in queries]==[baseline_prefix(counts,p) for p in queries]
        scan=timed(lambda:[baseline_prefix(counts,p) for p in queries])
        indexed=timed(lambda:[trie.autocomplete(p) for p in queries])
        print(f"{n} tokens | build {build:.6f}s | 150 prefix queries scan {scan:.6f}s trie {indexed:.6f}s | {scan/indexed:.2f}x")
    text="ab"*40000+"needle"+"ab"*20000;pattern="needle"
    expected=naive(text,pattern)
    for f in (naive,kmp,rabin_karp,z_search):
        assert f(text,pattern)==expected
        print(f"{f.__name__} pattern search: {timed(lambda:f(text,pattern)):.6f}s")
if __name__=="__main__":run()
