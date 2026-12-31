# Industrial Inventory & Parts Hierarchy System

**Status:** Runnable educational portfolio project; simulated manufacturing data, no production deployment.

## Business problem

An assembly plant maintains thousands of component SKUs and bills of materials (BOMs). Searching an unsorted list for every SKU is O(n). Recomputing inventory totals for every reporting interval scans the interval again. A part can appear multiple times beneath different subassemblies; merging those occurrences by SKU destroys hierarchy and understates material demand.

This project addresses ordered SKU lookup with a binary search tree and AVL rotations, inventory range queries and updates with segment and Fenwick trees, and assembly requirements and component procurement costs through post-order dynamic programming on an occurrence tree.

## Architecture and reproducible data

| File | Purpose |
|---|---|
| main.py | Inventory/BOM CSV generator, validation, occurrence hierarchy, CLI demonstration |
| trees.py | SearchTree (BST/AVL), SegmentTree, Fenwick, LazySegmentTree and RangeFenwick |
| dp.py | Companion DP algorithms for allocation, counting and computational planning |
| test_project.py | Unit tests and seeded comparisons against independent baselines |
| benchmark.py | Fair range-query benchmark; same input and ranges for each implementation |
| benchmark_results.txt | Actual benchmark output from development machine |

The dataset is **synthetic**, not factory telemetry. Commercial manufacturing BOMs and detailed inventories are often confidential; using a fixed seed makes experiments reproducible and protects real company data. The generator emits 2,000 SKUs and 31 BOM occurrences by default, with repeated components under different parent assemblies. The benchmark uses a separate seeded array of 25,000 synthetic stock values.

Run from this folder using Python 3.10 or newer (standard library only):

```bash
python main.py
python main.py --data data/synthetic --generate
python -m unittest -v
python benchmark.py
```

Generated CSVs are stored in data/synthetic/ and may be recreated. --generate intentionally replaces both files with the seed-42 dataset. To use your own tables, supply --data PATH containing both files.

| CSV | Column | Type / rule |
|---|---|---|
| inventory.csv | sku | positive unique integer |
| inventory.csv | description | nonempty string |
| inventory.csv | on_hand | nonnegative integer |
| inventory.csv | cost_cents | nonnegative integer cents |
| bom.csv | occurrence_id | positive unique integer |
| bom.csv | parent_id | occurrence ID; blank for exactly one root |
| bom.csv | sku | foreign key into inventory |
| bom.csv | quantity | strictly positive integer units per parent |

The loader validates references, duplicates, quantities and root uniqueness and detects cycles. A repeated SKU is allowed because the occurrence ID models its distinct place in the assembly.

## Explain, implement, run, analyse

### 1. Ordered lookup: binary search tree vs AVL

A node stores a key, value, two child pointers and height. BST left keys are smaller and right keys larger. Insert and delete preserve that invariant and update heights. AVL additionally maintains a balance factor of -1, 0 or +1; left-left, right-right, left-right and right-left violations trigger rotations. The four traversals expose different views of the same binary tree: inorder (sorted), preorder (parent first), postorder (children first), level order (breadth first). Depth counts edges from root, height counts nodes on longest branch.

Try:

```python
from trees import SearchTree, height
t = SearchTree(avl=True)
for k in [30, 10, 20]:
    t.insert(k, str(k))
print(t.traverse(), height(t.root))  # [10, 20, 30], 2
t.delete(10)
```

Sorted insertion can produce an ordinary BST chain. AVL costs additional rotation and height work but bounds tree height. Python dict offers faster average exact-key lookup, whereas an ordered tree supports order-sensitive operations.

### 2. Inventory quantity index

Sort inventory by SKU once; ranges are half-open positional intervals [left,right), not numeric SKU intervals. A segment tree combines subrange sums bottom-up. A Fenwick tree decomposes prefixes by removing the lowest set bit. Point updates simulate inventory changes; LazySegmentTree and RangeFenwick extend this to range addition and range sums. Compare array scan with indexed answers using the same queries.

### 3. BOM occurrence hierarchy

The BOM is a general rooted tree, separate from the binary search tree index. Parent IDs encode occurrences, not product identities. Lowest common ancestor finds the shared assembly containing two components. Post-order tree DP recursively multiplies quantities and aggregates demands for leaves by original SKU. For procurement costs it deliberately excludes intermediate assembly labor and purchased-assembly costs; it also does not reserve stock. Shortages flag aggregate leaf requirements greater than on-hand stock.

Verified sample output from seed 42:

```text
Synthetic SKU count: 2000; BOM occurrences: 31
AVL height: 11; SKU 10: COMP-00010
Stock total for first 100 SKUs after simulated +10 update: 96552 (Fenwick: 96552)
Assembly leaf procurement cost: 1140426 cents; distinct leaf SKUs: 11
Leaf shortages: {}
```

### 4. DP companion implementations

The core project uses tree DP for material rollup. The companion module covers memoized vs tabulated Fibonacci, 0/1 and unbounded knapsack (choose procurement items subject to capacity), minimum coin and count-of-ways coin change (unit-pack combinations), subset sum and equal partition (allocation feasibility), matrix-chain multiplication (compute-order optimization) and introductory state compression with a reachable-sums bitset. These are tested algorithm demonstrations, not implemented procurement policies.

| Algorithm | Time | Extra space |
|---|---|---|
| BST search/insert/delete | O(h); balanced O(log n), worst O(n) | search O(1), recursive mutations O(h) |
| AVL search/insert/delete | O(log n) | O(log n) recursive stack |
| Traversal | O(n) | O(h) DFS, O(width) level-order, plus output |
| Segment/Fenwick range sum & update | O(log n) | O(n) index |
| Segment tree build | O(n) | O(n) |
| Fenwick build (this implementation) | O(n log n) | O(n) |
| Lazy segment / two-BIT range add & query | O(log n) | O(n) |
| LCA with parent paths | O(h) | O(h) |
| BOM rollup | O(sum of distinct leaf-SKU map sizes across nodes) | O(n + demand-map entries) |
| Knapsack / coin | O(items x capacity) | O(capacity) |
| Bitset subset sum | O(n x target) bit-level work bound | O(target) bits |
| Matrix chain | O(n^3) | O(n^2) |

## Validation and benchmark

13 unittest cases passed on Python 3.12, including all four AVL rotation patterns, post-deletion balance checks, randomized range-update agreement, BOM repeated-SKU aggregation, cycle rejection, data roundtrip and DP examples. The benchmark uses the same seeded data and 2,000 ranges for each method, validates identical results, then reports median of five runs. Build costs are timed separately because index creation is not free. The observed timings in benchmark_results.txt depend on Python version, CPU and workload; they are **not** guaranteed speedups in production. For few short queries, plain list scans may outperform an index.

## Interview defence

- Why AVL rather than plain BST? Sorted inserts can create linear-height BSTs; rotations preserve ordering and logarithmic height.
- Why not a hash table? A hash table gives fast exact lookup but has no inherent sorted traversal or range order.
- When prefer Fenwick over segment? Prefix-sum arithmetic with compact storage; segment trees can generalize to other associative aggregations and lazy range operations.
- Why occurrence IDs? Two bolts under different assemblies represent separate demands even if SKU matches.
- How avoid misreporting shortages? Aggregate leaf quantities per SKU before comparing inventory; account for reservations and safety stock if added later.
- Why distinguish 0/1 and unbounded knapsack loop directions? Backward capacity iteration prevents reusing a 0/1 item, whereas forward iteration permits it.

Limits: in-memory and single-threaded; recursive unbalanced BST/deep BOM can exceed Python recursion limits, no persistence or concurrency; stock updates are simulations; no purchase-order optimization, labor costs, reservation or production control. Always validate real source data and business requirements before adopting these algorithms.
