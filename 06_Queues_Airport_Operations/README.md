# Airport Ground Operations Scheduler

## Executive brief
Consider an airport operations team dispatching ground-service tasks to a limited number of crews. First-come-first-served is fair in arrival order but may make urgent tasks wait behind routine work. This discrete-event simulator compares FIFO versus stable priority dispatch using the **same** task workload and crew count. It reports schedule records, overall and urgent mean waiting times, maximum wait and finish time. It is not live airport software or an operational recommendation.

## Run
Python 3.10+; standard library only.

```bash
python main.py
python main.py --crews 5
python main.py --csv data/example_bts_schema.csv --airport ATL --date 2025-01-01
python -m unittest -v
python benchmark.py
```

### Dataset
Default: fixed seed 42 generates 200 invented task arrivals across 720 minutes, durations 5–40 minutes and priorities 1–5 (1 is most urgent). Every Task has a unique ID, release time, positive duration and priority. The [example CSV](data/example_bts_schema.csv) is synthetic and only illustrates a data contract.

For optional real flight schedules, download the reporting carrier on-time performance flight CSV from the [U.S. Bureau of Transportation Statistics TranStats download page](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=b0-gvzr&gnoyr_VQ=FGJ). Select columns below (uppercase names; normalize exports if needed). Save manually to your local folder; do not distribute full downloaded data here.

| BTS CSV field | Meaning |
|---|---|
| FL_DATE | Flight date as YYYY-MM-DD |
| DEST | Destination airport code |
| CRS_ARR_TIME | Scheduled local arrival as HHMM (2400 allowed) |
| CANCELLED | Optional flag, 1 means canceled |

`python main.py --csv /path/to/download.csv --airport ATL --date 2025-01-01`

Loader filters one airport and date, excludes flagged cancellations, and maps scheduled arrival into minutes. Ground-service needs, durations and priorities are still **simulated**. Booked times are not observed turnaround times, and a flight date is not necessarily its destination arrival date when travel crosses midnight. A real BTS file was not downloaded or tested; CSV parsing was tested against the labeled synthetic fixture with the expected schema. No actual airline/airport data is bundled.

## Implementations
- FIFO uses `collections.deque`, constant-time removal from the front. CircularQueue demonstrates fixed-size wraparound, overflow and underflow; a deque permits both ends.
- Priority queue uses `heapq` with stable insertion order on ties. A separate min-heap tracks crew availability, and the monotonic event clock prevents previously idle crews from dispatching a task before its release.
- Each released task is enqueued once, assigned nonpreemptively only to a free crew; no task starts before release or overlaps another task on the same crew.
- Algorithm lab: BFS trace, interval activity selection, fractional knapsack, unit-duration job sequencing with deadlines, minimum overlapping platforms, Huffman prefix codes, and greedy-vs-DP coin counterexample.
- The greedy methods solve their stated constrained variants, not arbitrary scheduling. For coins [1,3,4], amount 6 greedy uses three coins but DP uses two.

## Measured synthetic example
Default 200 tasks, 2 crews:

| Metric (minutes) | FIFO | Priority |
|---|---:|---:|
| Overall mean wait | 717.45 | 740.88 |
| Mean wait of priority 1 tasks | 678.86 | 15.67 |
| Max wait | 1457 | 1747 |
| Finish time | 2203 | 2198 |

This deliberately overloaded synthetic system demonstrates a trade-off: urgent waits improve but overall and worst-case waits can worsen. It is not a performance guarantee. A practical dispatcher might add aging and capacity constraints, and validate with observed workload rather than using this model directly.

| Method | Time/space |
|---|---|
| List FIFO front removal | O(n) removal, O(n) storage |
| Deque and circular queue | O(1) end operations, O(n) storage |
| Heap priority | O(log n) insert/remove, O(n) storage |
| Event simulation (n tasks, c crews) | O(n log n + n log c) time, O(n+c) memory |
| BFS | O(V+E) time, O(V) extra |
| Interval selection, fractional knapsack | O(n log n) sorting |
| Deadline jobs | O(n log n + n²) worst-case slot scanning |
| Minimum platforms | O(n log n) |
| Huffman (k symbols, input length n) | O(n + k log k) tree construction plus code traversal |
| Coin DP (amount A, k denominations) | O(Ak) time, O(A) space |

### Benchmark
[Actual measured run](BENCHMARK.txt) benchmarks list front removal vs deque popleft on identical integer queues, median of five, verifying equal sums. Time excludes queue generation and measures only draining, not the entire simulator. In this run, draining 30,000 records took 0.094530 s with a list and 0.001899 s with a deque. Results depend on machine and workload.

### Interview guide
- Why use a heap instead of sorting pending tasks every dispatch?
- Why can FIFO make urgent tasks wait? What is starvation, and how could aging address it?
- When can a greedy algorithm be globally optimal? Give an example where local choice fails.
- Why can't scheduled flight arrival data tell us actual ground-service duration?
