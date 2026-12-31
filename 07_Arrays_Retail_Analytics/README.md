# Retail Transaction Intelligence Engine

**Project 07/09 · Arrays · Python 3.10+ · Retail analytics**

## Business problem

An online retailer must answer repeated date-range sales queries, identify the strongest sales window, reconcile transaction amounts, and model temporary adjustments to daily targets. Scanning every input row for every report wastes time. This project aggregates validated line values into a dense daily array and builds reusable range-query structures. It preserves business semantics instead of assuming cancellation flags and negative amounts always mean the same thing.

## Dataset and reproducibility

- Real source: Daqing Chen (2012), [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii), DOI [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), CC BY 4.0.
- UCI reports 1,067,371 transaction-line records over two years (December 2009–December 2011). The full workbook supplied by the learner was also processed successfully; see the validation results below.
- Download the original workbook or export both sheets into a combined UTF-8 CSV with one header. XLSX uses optional `openpyxl` in read-only mode and processes both sheets. CSV uses the standard library.
- The default demonstration generates **synthetic data** with a fixed random seed. This is reproducible without downloading a dataset, not a claim about the original retailer.
- Do not commit raw data, personal information, or credentials. The synthetic generator deliberately avoids real customer identifiers.

| Source field | Meaning |
|---|---|
| Invoice | String identifier; prefix C flags cancellations |
| StockCode | String product identifier |
| Description | Product description |
| Quantity | Signed integer units |
| InvoiceDate | Excel datetime, ISO datetime/date, or UCI-style month/day/year timestamp |
| Price | Unit price in GBP, parsed as Decimal |
| Customer ID | Nullable string identifier |
| Country | Customer country |

The loader also accepts common aliases InvoiceNo, UnitPrice and CustomerID. It counts malformed rows separately, retains otherwise valid lines with missing customer IDs and never silently deduplicates line items. Signed line value is Quantity × Price; a cancellation flag does not cause a second subtraction. Each line is rounded to integer pennies using half-even rounding before aggregation. Net line value is not recognized revenue, profit, or a reconciled accounting ledger. Days with no accepted recorded transactions are zero-filled between first and last valid dates; that does not prove the original data collection was complete. Date spans above 3660 days are refused.

## Run

From this folder:

```bash
python main.py
python main.py --start 2011-02-01 --end 2011-02-28 --window 7
python -m unittest -v
python benchmark.py
```

To use the original workbook:

```bash
python -m pip install openpyxl
python main.py --input /path/to/online_retail_II.xlsx
python main.py --input /path/to/transactions.csv
```

The default demonstration requires no dependencies other than Python.

## Explain → implement → run → analyse

1. **Validate input:** `retail.py` streams parsed rows and builds daily and country/day totals using integer pennies. Read the counts to understand what entered the KPI.
2. **Represent the calendar:** a tuple stores dates; a list stores dynamic daily totals. `PrefixSales` snapshots the values in an immutable tuple and builds a cumulative sum array with initial zero.
3. **Answer range queries:** the same half-open [start, end) range is answered by a per-day scan versus subtracting two prefix entries. The CLI reports their agreement. Its user-facing end date is inclusive.
4. **Rolling analysis:** sliding windows remove the oldest daily value and add the newest; Kadane's algorithm finds the largest contiguous deviation from the stated daily target. A positive deviation is above target, not profit. An all-negative interval still returns its least-bad day.
5. **Other array operations:** two-pointer matching works on sorted integer totals (returns positions in sorted values, not original transaction IDs); static and dynamically extended difference arrays model hypothetical range additions, not actual corrections; matrices represent country/day totals and can transpose or rotate. Rotation is a general array exercise, not chronological reordering for reporting. LIS computes a strictly increasing subsequence of daily totals, not necessarily contiguous.
6. **Compare engineering decisions:** search and sort implementations in `algorithms.py` are companion techniques. Tests validate expected outputs, repeated and missing values, empty arrays, negative values, range endpoints, and a CSV round-trip.
7. **Benchmark:** `benchmark.py` times median of five runs with identical query/update workloads, and asserts matching outputs. It reports prefix preprocessing and aggregation separately. No artificial comparison of Excel loading against a cached index.

## Actual real-workbook validation (Python 3.12.16, openpyxl 3.1.5)

The complete original-format XLSX workbook was read locally in read-only mode; raw data was not published. The CLI completed in approximately 105.5 seconds including reading, parsing and analysis.

```text
Rows accepted=1,067,371, rejected=0, missing customers=243,007, cancellation flags=19,494
Calendar: 2009-12-01 through 2011-12-09 (739 days)
Signed net line value: £19,287,250.55 (scan agrees: True )
Best 7-day period: 2010-12-01 through 2010-12-07 = £561,532.96
Best target-deviation interval: 2009-12-01 through 2011-12-09 = £18,548,250.55
Strict increasing daily totals subsequence length: 54
Country matrix: 739 x 43
```

These are results of the documented parsing and rounding rules, not independently reconciled company accounts. Missing customer IDs are counted and retained. Zero rejected rows means all rows pass the implemented schema/value checks; it does not establish complete semantic data quality.

## Actual synthetic demonstration (Python 3.12.16)

```text
Rows accepted=2,709, rejected=0, missing customers=381, cancellation flags=184
Calendar: 2011-01-02 through 2011-06-29 (179 days)
Signed net line value: £340,521.27 (scan agrees: True )
Best 7-day period: 2011-01-09 through 2011-01-15 = £17,913.26
Best target-deviation interval: 2011-01-02 through 2011-06-29 = £161,521.27
Strict increasing daily totals subsequence length: 22
Country matrix: 179 x 3
```

Measured timings for an 11,066-row synthetic stream and 4,000 queries/adjustments are in [BENCHMARK_RESULTS.txt](BENCHMARK_RESULTS.txt). On that run, indexing reduced range scan from 82.54 ms to 1.35 ms (about 61×), excluding the separately measured prefix build; batch difference arrays reduced adjustment time from 86.83 ms to 1.57 ms (about 55×). Results measure this actual environment and workload, not production service guarantees. For only one small query, building an index may cost more than scanning.

## Complexity and tradeoffs

Let N = raw rows, n = calendar days, c = countries, q = queries, k = window width, R = numeric key span, b = bucket count, d = decimal digits.

| Technique | Time | Extra space |
|---|---|---|
| Aggregate rows + calendar matrix | O(N + nc) expected | O(nc) |
| Scan q ranges | O(qn) worst | O(1) per query |
| Prefix build + q lookups | O(n + q) | O(n) |
| Sliding window / Kadane | O(n) | O(k) initial slice / O(1) |
| Two pointers after sorting | O(n), sorting extra | O(1) |
| Difference array m updates | O(m+n) | O(n) |
| Static / dynamic extension | O(n) snapshots / amortized growth | O(n) |
| Matrix transpose or rotation | O(nc) | O(nc) |
| Linear search | O(n) | O(1) |
| Binary search (iterative / recursive) | O(log n) | O(1) / O(log n) |
| Binary search on answer | O(log R) predicate calls | O(1) plus predicate cost |
| Rotated search | O(log n) distinct; O(n) with duplicate ambiguity | O(1) |
| Ternary search on sorted array | O(log n) | O(1) |
| Exponential search | O(log p) for first hit at position p; O(log n) worst | O(1) |
| LIS tails | O(n log n) | O(n) |

Sorting implementations return new arrays, so all allocate at least O(n) for output/copy. Stable means equal-key records preserve their original relative order; these scalar demos do not encode payloads. For record sorting use a proper stable key-based method or Python's built-in Timsort.

| Sort | Best / average / worst | Stability of technique | Extra workspace (excluding copy) |
|---|---|---|---|
| Bubble | n / n² / n² | Stable | O(1) |
| Selection | n² / n² / n² | Unstable | O(1) |
| Insertion | n / n² / n² | Stable | O(1) |
| Merge | n log n / n log n / n log n | Stable | O(n) peak |
| Quicksort (3-way) | n all equal / n log n / n² | Unstable | O(n) worst stack |
| Quickselect | n / n / n² | Not a sorting algorithm | O(1) |
| Heap | n all equal / n log n / n log n | Unstable | O(1) |
| Counting | n+R / n+R / n+R | Histogram scalar version only | O(R) |
| Radix | n·d / n·d / n·d | Stable digit passes | O(n+10) |
| Bucket | n+b / n+n²/b+b under uniform distribution / n² | Stable with stable within-bucket insertion | O(n+b) |

Counting guards huge spans; radix handles negative integers by offset; bucket uses roughly sqrt(n) buckets. Binary, ternary, exponential and two-pointer methods require sorted input; binary-on-answer requires a monotone feasibility predicate. Numeric non-comparison sorts require integer values.

## Interview guide

1. **Why prefix sums?** A fixed daily array allows a one-time O(n) build and O(1) interval queries. Rebuilding after frequent point updates can be costly; a Fenwick or segment tree is preferable if updates and queries interleave often.
2. **How do you prevent incorrect cancellations?** Preserve the observed quantity/price sign and count the invoice prefix separately for review; never subtract twice.
3. **What changes if calendar data is incomplete?** Don't silently treat missing source coverage as zero revenue; validate coverage and retain an explicit quality indicator before publishing metrics.
4. **Why use integer pennies?** Binary floating point can accumulate rounding errors. The documented line-rounding rule gives reproducible arithmetic.
5. **Why benchmark the same daily array?** Separating ingestion from repeated computation isolates the algorithmic advantage without exaggerating speedup.
6. **Can two pointers identify invoice duplicates?** No. It identifies value pairs in sorted totals; exact duplicate policy requires identifiers and business logic.
7. **Why not use counting sort for every dataset?** A wide key span can make memory enormous. Comparison sorting is generally safer for unconstrained values.

## Limitations and next steps

This is an offline historical analysis tool, not a forecast, fraud model, or live retail dashboard. Large XLSX imports depend on installed optional package and accessible workbook. The complete original-format workbook run was verified in this environment; its reported line values have not been independently reconciled against an accounting ledger. Use the supplied scripts to verify your own copy. Extend the model with validated business rules, explicit calendar coverage controls, date indexing with binary search and a Fenwick tree for mutable reporting if needed.
