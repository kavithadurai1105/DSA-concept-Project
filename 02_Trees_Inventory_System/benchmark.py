"""Same range queries across list and tree index; no dataset IO included."""
from random import Random
from statistics import median
from time import perf_counter
from trees import SegmentTree,Fenwick

def timed(fn,repeats=5):
    durations=[]
    for _ in range(repeats):
        t=perf_counter(); result=fn();durations.append((perf_counter()-t)*1000)
    return median(durations),result

if __name__=="__main__":
    rng=Random(42)
    n,q=25_000,2_000
    values=[rng.randrange(100,2000) for _ in range(n)]
    ranges=[(l,rng.randrange(l+1,n+1)) for l in (rng.randrange(n) for _ in range(q))]
    s=SegmentTree(values);f=Fenwick(values)
    funcs=[("List sum",lambda:[sum(values[l:r]) for l,r in ranges]),
        ("Segment tree",lambda:[s.query(l,r) for l,r in ranges]),
        ("Fenwick tree",lambda:[f.query(l,r) for l,r in ranges])]
    times=[]
    for name,fn in funcs:times.append((name,*timed(fn)))
    assert all(x[2]==times[0][2] for x in times)
    print(f"Seed 42, {n:,} synthetic stock values, {q:,} identical range queries; median of 5 runs")
    print("Index creation excluded (measured separately below); milliseconds")
    for label,ms,_ in times:print(f"{label}: {ms:.3f} ms")
    for label,cls in [("Segment tree",SegmentTree),("Fenwick tree",Fenwick)]:
        ms,_=timed(lambda:cls(values));print(f"{label} build: {ms:.3f} ms")
