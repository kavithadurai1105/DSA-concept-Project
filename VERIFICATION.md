# Verification results

**Executed on December 31, 2026 using Python 3.12.16 on Linux.**

The integrated command `python verify_all.py --demos --benchmarks` completed with exit code 0. It ran each project from its own directory: all nine unit-test suites, default runnable demos and benchmark scripts.

| Project | Unit tests passed | Demo | Benchmark |
|---|---:|---|---|
| [01_Graphs_Urban_Transit](01_Graphs_Urban_Transit/README.md) | 9 | Passed | Executed |
| [02_Trees_Inventory_System](02_Trees_Inventory_System/README.md) | 13 | Passed | Executed |
| [03_Hash_Tables_Claims](03_Hash_Tables_Claims/README.md) | 7 | Passed | Executed |
| [04_Tries_Digital_Library](04_Tries_Digital_Library/README.md) | 8 | Passed | Executed |
| [05_DSU_Telecom_Network](05_DSU_Telecom_Network/README.md) | 5 | Passed | Executed |
| [06_Queues_Airport_Operations](06_Queues_Airport_Operations/README.md) | 8 | Passed | Executed |
| [07_Arrays_Retail_Analytics](07_Arrays_Retail_Analytics/README.md) | 10 | Passed | Executed |
| [08_Stacks_Financial_Engine](08_Stacks_Financial_Engine/README.md) | 8 | Passed | Executed |
| [09_Linked_Lists_Logistics](09_Linked_Lists_Logistics/README.md) | 7 | Passed | Executed |

**Total: 75 tests passed across nine independent projects.**

Each project contains a recorded benchmark example and the script to reproduce it. Timing varies with hardware, process load and input size; equivalence checks and the code tests matter more than a particular speedup.

## Data validation scope

- **Graphs:** downloaded and inspected the official MTA regular subway GTFS ZIP; Route A loader run verified against the 2026-10-28 version (located through its feed metadata). See the project README for exact trip and graph counts. The demo is not live routing.
- **Tries:** downloaded and processed Project Gutenberg eBook #11 (public-domain literary text); see the project README for observed token counts and source. The default benchmark uses synthetic terms.
- **Trees, Hash Tables, DSU, Stacks and Linked Lists:** deterministic synthetic datasets or fixtures; no employer, patient, infrastructure or other private records included.
- **Queues:** deterministic non-preemptive dispatch simulation; optional official BTS CSV loader exercised with a synthetic schema-compatible fixture. Actual flight CSV ingestion is not claimed.
- **Arrays:** processed the complete original-format UCI Online Retail II workbook supplied for the project: 1,067,371 accepted transaction lines across 739 calendar days and 43 countries. Scan and prefix queries agreed. Missing customer IDs were counted and retained. The raw workbook was not published; see the project README for the parsing rules and observed results.

These are educational industry-inspired implementations with documented constraints and test coverage; not production systems, independent audits or a claim that every possible input has been tested.
