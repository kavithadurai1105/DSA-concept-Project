# Logistics Dispatch Route Manager
**Status:** Runnable learning implementation using synthetic dispatch records.

## Business problem
A dispatcher maintains a route of scheduled stops. Rush orders and cancellations change the sequence; reversing a route or merging two ordered schedules is useful in a dispatch planning simulation. Linked lists allow a dispatcher already positioned at a known stop to insert the next stop without shifting all following entries.

## Quick start
Python 3.10+, no third-party dependencies.
```sh
python main.py
python companion.py
python -m unittest -v
python benchmark.py
```
The demo takes six generated stops, inserts RUSH after S0002, removes S0004, finds the middle, reverses the route, detects an intentional circular route and merges sorted routes.

## Data
No real courier or customer records are used. generate_stops(n, seed=42) creates deterministic fictional delivery stops. Stop(eta_min, stop_id, parcels) validates nonnegative ETA in minutes, nonempty ID and positive parcel count. The stops initially have ETAs spaced eight minutes apart and 1–12 parcels randomly assigned with a fixed seed. ETA is a scheduling key, not a road-network travel time; altered sequences may not be ETA-sorted. IDs are assumed unique within a route for lookup/removal; if users supply duplicates those operations affect the first match. The merge requires already sorted input (by ETA, stop ID, parcels); it copies into a fresh linear list.

## Core implementation
- LinkedRoute implements singly, doubly and circular singly-linked modes and maintains head, tail and size; circular iteration is bounded by size.
- Insertion at a known node is O(1); the caller must supply a node from that route. Lookup by ID is O(n), therefore insertion/removal by ID is O(n). Tail append is O(1). Removing a singleton leaves both head and tail empty.
- Reversal iterates through pointers in O(n) time/O(1) auxiliary space. Doubly-linked pointers are updated together; circular lists temporarily break and restore the ring.
- Recursive reversal demonstrates the same logic with O(n) call stack, limited to linear singly-linked routes of at most 500 stops to avoid Python recursion limits.
- Floyd's slow/fast pointers detect a cycle and find its entry in O(n) time/O(1) auxiliary memory. A circular route deliberately returns its head.
- Middle lookup uses slow and fast pointers for linear routes (second middle for even n), or a bounded walk in circular mode. Merge consumes two sorted streams in O(n+m) time with O(n+m) output storage.

## Companion curriculum lab (not dispatch features)
companion.py implements memoized Fibonacci, power-set subsets, permutations, combination sum, N-Queens, Sudoku, grid word search, rat-in-maze paths, and grid DP unique paths/minimum path sum. Fibonacci recursion satisfies F(n)=F(n-1)+F(n-2), and naïve recursion repeats subtrees; caching computes n distinct states. Backtracking branches into candidate choices, prunes invalid paths and undoes each choice. Subsets enumerate 2^n outputs, permutations n! (with duplicates if supplied duplicate values), N-Queens and other puzzles may be exponential; use small fixtures. Grid DP uses O(rows*columns) time and O(columns) rolling space for rectangular grids with right/down movements. Maze paths explore four directions without revisits. These are illustrative algorithms, not industrial routing algorithms.

## Benchmark and validation
benchmark.py compares 2,000 equivalent insertions after a known cursor in a Python list versus a linked list. Both start at the same position, setup excluded, and final routes are checked for identical order. benchmark_results.txt records actual median timings of three trials. Linked nodes incur allocation and pointer overhead; Python lists can win for small workloads and random indexing. Results are machine-specific and the comparison does not claim lookup by ID is constant time.

## Limitations and interview guide
This is a route sequence simulator, not a vehicle routing optimizer, spatial model, concurrency-safe dispatcher or live routing service. Real implementations would validate IDs and node membership, track capacity and time windows, and reconcile persisted updates. The explicit cursor-insertion API is intentionally low-level.
1. When does a linked route outperform a Python list, and why might a list win?
2. What precondition makes cursor insertion O(1)?
3. Why does Floyd's method work in a cyclic list, and how does it locate the entry?
4. Why does recursive reversal need more memory than iterative reversal?
5. Why is sorted merging O(n+m) rather than repeatedly sorting?
