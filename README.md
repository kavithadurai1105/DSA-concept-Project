# DSA-concept-Project

**Advanced Python Data Structures & Algorithms | Industry-focused engineering portfolio**

This repository contains nine independent Python projects, each centered on a different data structure and integrating relevant algorithms and engineering trade-offs. Each implementation addresses a defined business problem, validates inputs, compares alternative approaches and documents its constraints.

## Project index

| # | Project | Primary focus |
|---|---|---|
| 1 | [Graphs — Urban Transit Route & Disruption Analyzer](01_Graphs_Urban_Transit/README.md) | Graph representation, route choice and connectivity |
| 2 | [Trees — Industrial Inventory & Parts Hierarchy](02_Trees_Inventory_System/README.md) | Search indexes, assemblies and range queries |
| 3 | [Hash Tables — Insurance Claims Deduplication](03_Hash_Tables_Claims/README.md) | Event replay, version conflicts and lookup |
| 4 | [Tries — Digital Library Search Engine](04_Tries_Digital_Library/README.md) | Autocomplete, spelling and string search |
| 5 | [Disjoint Set Union — Telecom Network Optimizer](05_DSU_Telecom_Network/README.md) | Connectivity, redundant links and network cost |
| 6 | [Queues — Airport Ground Operations](06_Queues_Airport_Operations/README.md) | Task prioritization and scheduling simulation |
| 7 | [Arrays — Retail Transaction Intelligence](07_Arrays_Retail_Analytics/README.md) | Efficient repeated sales-range and trend queries |
| 8 | [Stacks — Financial Formula Validation](08_Stacks_Financial_Engine/README.md) | Parsing, operator precedence and evaluation |
| 9 | [Linked Lists — Logistics Dispatch Route Manager](09_Linked_Lists_Logistics/README.md) | Route editing, linked-list operations and recursion |

The [algorithm coverage reference](SYLLABUS.md) maps the nine data structures and eight algorithm categories to the projects, including standalone reference implementations where an algorithm does not belong in the core business workflow. Each project has its own source code, technical documentation, tests and benchmark runner.

## Quick start

Use Python 3.10 or later. The offline demos and unit tests are designed to use the Python standard library; individual project guides describe any optional dependencies for real datasets.

From the repository root:

```bash
python verify_all.py --demos
```

To run one project:

```bash
cd 01_Graphs_Urban_Transit
python main.py
python -m unittest discover -v
python benchmark.py
```

To rerun benchmarks across all projects:

```bash
python verify_all.py --benchmarks
```

## Code quality checks

The runtime demos and tests use the standard library. To run the optional formatter and linter used for this repository:

```bash
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
```

The repository configuration targets Python 3.10 and newer.

## Data and reproducibility

The project guides document public-data sources and local loaders where available. Where proprietary workflows or convenient public datasets are unavailable, the demonstrations use clearly labeled deterministic synthetic data. Small fixtures support repeatable tests; large raw data and personal records are not committed. Read each project's data contract and limitations before interpreting its output.

Benchmarks compare defined workloads on the same inputs. Recorded timings are machine-specific examples, not guarantees of performance in production. The projects are reproducible prototypes and simulations, not production deployments.

## Engineering validation

Each project documents its business problem, input data, design choices, complexity and trade-offs. The demos, unit tests and benchmarks provide reproducible checks for the implementations.

See [Verification results](VERIFICATION.md) for executed checks. The portfolio demonstrates practical Python implementation, algorithm selection and evaluation.
