"""Industrial inventory and bill-of-materials occurrence tree. Run python main.py."""
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from random import Random
from trees import SearchTree, SegmentTree, Fenwick, height

@dataclass(frozen=True)
class Part:
    sku: int
    description: str
    on_hand: int
    cost_cents: int

@dataclass(frozen=True)
class Occurrence:
    occurrence_id: int
    parent_id: int | None
    sku: int
    quantity: int

def generate_data(seed: int = 42, count: int = 2000) -> tuple[list[Part],list[Occurrence]]:
    if count < 20: raise ValueError("at least 20 SKUs required")
    rng=Random(seed)
    parts=[Part(i,f"COMP-{i:05d}",rng.randrange(100,2000),rng.randrange(50,15000)) for i in range(1,count+1)]
    bom=[Occurrence(1,None,1,1)]
    for group in range(2,7):
        bom.append(Occurrence(group,1,group,1))
        for _ in range(5):
            bom.append(Occurrence(len(bom)+7,group,rng.randrange(7,21),rng.randrange(1,9)))
    return parts,bom

def write_data(folder: Path, inventory: list[Part], bom: list[Occurrence]) -> None:
    folder.mkdir(parents=True,exist_ok=True)
    for file,rows,headers in [
        ("inventory.csv",inventory,["sku","description","on_hand","cost_cents"]),
        ("bom.csv",bom,["occurrence_id","parent_id","sku","quantity"])]:
        with (folder/file).open("w",newline="",encoding="utf-8") as f:
            writer=csv.writer(f)
            writer.writerow(headers)
            writer.writerows(tuple(getattr(row,h) for h in headers) for row in rows)

def load_data(folder: Path) -> tuple[list[Part],list[Occurrence]]:
    with (folder/"inventory.csv").open(newline="",encoding="utf-8") as f:
        parts=[Part(int(r["sku"]),r["description"],int(r["on_hand"]),int(r["cost_cents"])) for r in csv.DictReader(f)]
    with (folder/"bom.csv").open(newline="",encoding="utf-8") as f:
        bom=[Occurrence(int(r["occurrence_id"]),int(r["parent_id"]) if r["parent_id"] else None,int(r["sku"]),int(r["quantity"])) for r in csv.DictReader(f)]
    validate(parts,bom)
    return parts,bom

def validate(parts,bom):
    skus={p.sku for p in parts}
    if len(skus)!=len(parts) or any(p.sku<=0 or not p.description.strip() or min(p.on_hand,p.cost_cents)<0 for p in parts):
        raise ValueError("invalid or duplicate SKU")
    ids={o.occurrence_id for o in bom}
    if len(ids)!=len(bom) or sum(o.parent_id is None for o in bom)!=1:
        raise ValueError("BOM needs one root and unique occurrence IDs")
    parent={o.occurrence_id:o.parent_id for o in bom}
    for o in bom:
        if o.sku not in skus or o.quantity<=0 or o.occurrence_id<=0 or (o.parent_id is not None and o.parent_id not in ids):
            raise ValueError("invalid BOM occurrence")
    for o in bom:
        seen=set()
        cursor=o.occurrence_id
        while cursor is not None:
            if cursor in seen: raise ValueError("BOM cycle")
            seen.add(cursor)
            cursor=parent[cursor]

class BOM:
    def __init__(self, inventory: list[Part], bom: list[Occurrence]):
        validate(inventory,bom)
        self.by_id={o.occurrence_id:o for o in bom}
        self.parts={p.sku:p for p in inventory}
        self.children={o.occurrence_id:[] for o in bom}
        self.root=next(o.occurrence_id for o in bom if o.parent_id is None)
        for o in bom:
            if o.parent_id is not None: self.children[o.parent_id].append(o.occurrence_id)

    def lca(self,a:int,b:int)->int:
        if a not in self.by_id or b not in self.by_id: raise KeyError("unknown occurrence ID")
        ancestors=set()
        cursor=a
        while cursor is not None:
            ancestors.add(cursor)
            cursor=self.by_id[cursor].parent_id
        cursor=b
        while cursor not in ancestors:
            cursor=self.by_id[cursor].parent_id
        return cursor

    def rollup(self)->tuple[int,dict[int,int]]:
        """Post-order tree DP: component requirements and leaf procurement cost.
        Assembly occurrences expand, not purchased; only leaves are purchased."""
        def visit(i):
            o=self.by_id[i]
            if not self.children[i]:
                return self.parts[o.sku].cost_cents*o.quantity,{o.sku:o.quantity}
            total, counts=0,{}
            for child in self.children[i]:
                cost,demand=visit(child)
                total+=cost*o.quantity
                for sku,units in demand.items():
                    counts[sku]=counts.get(sku,0)+units*o.quantity
            return total,counts
        return visit(self.root)

def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=Path("data/synthetic"))
    parser.add_argument("--generate",action="store_true",help="regenerate fixed-seed synthetic CSV")
    args=parser.parse_args()
    exists=[(args.data/name).is_file() for name in ("inventory.csv","bom.csv")]
    if args.generate or not any(exists):
        write_data(args.data,*generate_data())
    elif not all(exists):
        parser.error("both inventory.csv and bom.csv must be present")
    parts,bom=load_data(args.data)
    avl=SearchTree(avl=True)
    for p in parts: avl.insert(p.sku,p.description)
    ordered=sorted(parts,key=lambda p:p.sku)
    stocks=[p.on_hand for p in ordered]
    segment,fenwick=SegmentTree(stocks),Fenwick(stocks)
    segment.set(0,stocks[0]+10);fenwick.add(0,10)
    assembly=BOM(parts,bom)
    cost,needs=assembly.rollup()
    n=min(100,len(stocks))
    demo_sku=ordered[min(9,len(ordered)-1)].sku
    print(f"Synthetic SKU count: {len(parts)}; BOM occurrences: {len(bom)}")
    print(f"AVL height: {height(avl.root)}; SKU {demo_sku}: {avl.search(demo_sku).value}")
    print(f"Stock total for first {n} SKUs after simulated +10 update: {segment.query(0,n)} (Fenwick: {fenwick.query(0,n)})")
    print(f"Assembly leaf procurement cost: {cost} cents; distinct leaf SKUs: {len(needs)}")
    print("Leaf shortages:",{s:n for s,n in needs.items() if n>assembly.parts[s].on_hand})

if __name__=="__main__": run()
