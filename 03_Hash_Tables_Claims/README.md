# Insurance Claims Deduplication Engine

## Business problem

A claim feed can replay a delivered event, legitimately update the same claim, or send conflicting content under an existing event or version. Reprocessing a replay creates duplicate work; treating every repeated claim ID as duplicate loses valid updates. This project distinguishes these cases and reports an auditable current-state snapshot. It is an educational simulation, not an adjudication or fraud prediction system.

## Data and run

Python 3.10+; standard library only. No real patient data. The reproducible generator uses seed 42 and emits synthetic claims, versions, replays and conflicts. It is not a measured payer distribution or a representation of any insurer.

| CSV field | Meaning |
|---|---|
| event_id | Immutable event identifier |
| claim_id | Synthetic claim identifier |
| version | Positive integer ordering within one claim |
| status | pending, approved, denied, adjusted |
| billed_cents | Nonnegative integer amount (cents) |

```sh
python main.py
python main.py --claims 2000 --generate synthetic_claims.csv
python main.py --csv synthetic_claims.csv
python -m unittest -v
python benchmark.py
python bit_lab.py
```

Default observed output (before/after replay grouping the synthetic inputs are unchanged):

```text
Events=1418, exact replays=143, event conflicts=0, version conflicts=25, current claims=975
Status counts: {'approved': 113, 'denied': 130, 'pending': 732}
```

## Explain → implement → analyze

1. Validate input IDs, statuses and quantities; define what one event and one claim mean.
2. Hash event IDs with deterministic UTF-8 FNV-1a. A separate hash keyed by claim plus version detects contradictory version content. Chaining compares full keys; hash collisions are not business duplicates.
3. Ignore exact replays, quarantine affected claim IDs for conflicting event IDs or same-version different content, and retain highest numeric version elsewhere (identical ties break by event ID). No assumption about file order.
4. Count statuses for the resulting current claim snapshot. ClaimCache demonstrates a bounded LRU cache for a static snapshot. A new audit requires a new cache.
5. Compare a linear-scan baseline using the same policies to the chained index. Linear scan has O(n²) worst-case time; average indexed processing is O(n) for good distribution and typical bounded conflict groups, worst case O(n²) with collisions or concentrated conflicts. Both use O(n) memory. Hashing itself scales with key length.
6. Compare collision handling: chaining, linear probing (primary clustering), quadratic probing (prime capacity, occupied fraction below 0.45), and double hashing (nonzero step modulo a prime). Open addressing uses tombstones for deletion. Resizing is O(n), expected constant amortized insertion under appropriate distribution. Worst-case individual lookup O(n).
7. Bit lab covers truth tables, bit masks, shifts, parity, powers of two, set-bit counting (Kernighan), subsets O(2^n n), bit access/update and XOR swap/unique. Python integers have variable width; negative right shift rounds down and NOT is defined as ~x = -x-1. XOR tricks have restrictions (single assumes all others pairwise cancel).

## Evidence and interview defence

Seven unittest cases exercise replays, out-of-order versions, conflict quarantine, CSV roundtrip, cache bounds, hash variants, tombstones and bit operations. See [measured benchmark](benchmark_results.txt) for median of three end-to-end audits over equal fixed synthetic events after verifying equality. Timings use perf_counter; environment and Python version affect them, not production SLAs.

- Why not a set of claim IDs? Claims legitimately change; event ID and version serve different roles.
- Is a matching hash proof of equality? No; compare full keys.
- Why quarantine instead of latest-row-wins? Ordering is a business contract. Equal versions with different content are unresolved.
- Trade-off: maintain an index for repeated lookup at memory/rehashing cost. Python's native dict is usually faster than educational pure-Python tables.
- Limitations: in-memory batch simulation, no distributed idempotency, no event-time SLA, no security-sensitive hash usage, no durable audit logs. Real use needs validated producer contracts, persistent transactions, retention, and privacy controls.
