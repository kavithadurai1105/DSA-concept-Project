"""Same queries and daily-sales input; no data-loading time mixed into index benchmark."""
from medianbench import timed
from main import synthetic_rows
from retail import DailySales,PrefixSales,DifferenceArray
import platform
import random


def main():
    data=DailySales.ingest(synthetic_rows(days=730))
    index=PrefixSales(data.values)
    rng=random.Random(811)
    n=len(data.values)
    queries=[sorted((rng.randrange(n+1),rng.randrange(n+1))) for _ in range(4000)]
    def scan(): return [index.scan(l,r) for l,r in queries]
    def prefix(): return [index.query(l,r) for l,r in queries]
    assert scan()==prefix()
    ops=[(l,r,rng.randint(-999,999)) for l,r in queries]
    def naive():
        output=[0]*n
        for l,r,d in ops:
            for i in range(l,r): output[i]+=d
        return output
    def diff():
        array=DifferenceArray(n)
        for l,r,d in ops: array.add(l,r,d)
        return array.materialize()
    assert naive()==diff()
    print(platform.python_version(), platform.system())
    print(f"SYNTHETIC: {data.accepted} rows; {n} days; {len(queries)} identical queries/batch adjustments")
    for name,fn in (("aggregation (including synthetic generation)",lambda: DailySales.ingest(synthetic_rows(days=730))),
                    ("prefix build",lambda: PrefixSales(data.values)),("range scan",scan),("prefix query",prefix),
                    ("naive batch adjustment",naive),("difference array batch",diff)):
        print(f"{name}: {timed(fn):.4f} ms median (5 runs)")
    print("All output equivalence assertions passed.")

if __name__=="__main__": main()
