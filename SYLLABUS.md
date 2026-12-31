# DSA syllabus coverage guide

This portfolio follows a nine-project structure (one primary data structure per industry project). Algorithm categories are integrated into projects; techniques that are not genuine business requirements are kept as small, separately testable companion demonstrations inside the relevant project. This prevents forcing unsuitable methods into an industry solution.

## Data structures

| Syllabus topic | Project | Techniques to explore in the project |
|---|---|---|
| Arrays | [07 Retail](07_Arrays_Retail_Analytics/) | Static and dynamic arrays; prefix sums and difference arrays; sliding window; two pointers; Kadane's algorithm; 2D arrays and matrix operations; rotation |
| Disjoint set union | [05 Telecom](05_DSU_Telecom_Network/) | Union by rank/size; path compression; cycle detection; connected components; Kruskal's MST |
| Graphs | [01 Transit](01_Graphs_Urban_Transit/) | Adjacency lists and matrices; weighted/unweighted and directed/undirected graphs; representation time/space trade-offs |
| Hash tables | [03 Claims](03_Hash_Tables_Claims/) | Hash functions; chaining; linear/quadratic probing and double hashing; load factor and rehashing; caching; frequency counting; deduplication |
| Linked lists | [09 Logistics](09_Linked_Lists_Logistics/) | Singly, doubly and circular; iterative/recursive reversal; Floyd cycle detection; merge two sorted lists; middle node |
| Queues | [06 Airport](06_Queues_Airport_Operations/) | Simple FIFO, circular, deque, heap-backed priority queue; task scheduling; BFS queue behaviour (also used in Transit) |
| Stacks | [08 Financial](08_Stacks_Financial_Engine/) | LIFO; balanced parentheses; infix, postfix and prefix expression handling; monotonic next greater/smaller stack; min stack |
| Trees | [02 Inventory](02_Trees_Inventory_System/) | Binary trees; BST insert/delete/search; inorder, preorder, postorder, level-order traversals; height/depth; AVL rotations; segment tree; Fenwick tree; LCA |
| Tries | [04 Library](04_Tries_Digital_Library/) | Insert, exact search, prefix search, autocomplete, spelling suggestions; binary IP-prefix lookup companion |

## Algorithm categories

| Syllabus category | Project(s) | Techniques and variants |
|---|---|---|
| Bit manipulation | [03 Claims](03_Hash_Tables_Claims/) | AND, OR, XOR, NOT and truth tables; shifts; power-of-two test; Brian Kernighan bit counting; subset masks; XOR swap and single-number trick; get/set/clear/toggle bit; parity; multiply and divide by two |
| Dynamic programming | [02 Inventory](02_Trees_Inventory_System/), [04 Library](04_Tries_Digital_Library/), [07 Retail](07_Arrays_Retail_Analytics/), [09 Logistics](09_Linked_Lists_Logistics/) | Memoization and tabulation; 0/1 and unbounded knapsack; LCS, LIS, Levenshtein distance; coin change (minimum coins and number of ways); subset sum and equal partition; matrix chain multiplication; palindrome partitioning; grid paths and minimum path sum; tree DP; Fibonacci pattern; intro state compression |
| Graph algorithms | [01 Transit](01_Graphs_Urban_Transit/), [05 Telecom](05_DSU_Telecom_Network/) | BFS, DFS, Dijkstra, Bellman–Ford, Floyd–Warshall; topological sort (Kahn and DFS); Kruskal and Prim minimum spanning trees; directed/undirected cycle detection; connected components; strongly connected components (Tarjan and Kosaraju); bipartite check |
| Greedy algorithms | [06 Airport](06_Queues_Airport_Operations/), [05 Telecom](05_DSU_Telecom_Network/) | Activity selection, fractional knapsack, Huffman coding, deadline job sequencing, minimum platforms; greedy vs DP counterexample; MST application |
| Recursion and backtracking | [09 Logistics](09_Linked_Lists_Logistics/) | Subsets, permutations, N-Queens, Sudoku, combination sum, grid word search, maze solving; recursion tree and recurrence basics |
| Searching | [07 Retail](07_Arrays_Retail_Analytics/) | Linear search, binary search iterative/recursive, binary search on answer, rotated sorted array, ternary search, exponential search |
| Sorting | [07 Retail](07_Arrays_Retail_Analytics/) | Bubble, selection, insertion, merge, quicksort/quickselect, heap, counting, radix and bucket sorts; stability and time/space trade-offs |
| String algorithms | [04 Library](04_Tries_Digital_Library/) | Naive matching, KMP, rolling-hash Rabin–Karp, Z algorithm, longest common substring, longest palindromic substring, anagram detection, string hashing |

## How to use this checklist

For each technique, read the implementation and its tests in the linked project. Run the project demo, explain why the algorithm suits the stated problem, identify its complexity and failure cases, and compare alternatives. A passed code test is evidence of implementation, not evidence of learner mastery. The project README explains which features are core and which are companion exercises.
