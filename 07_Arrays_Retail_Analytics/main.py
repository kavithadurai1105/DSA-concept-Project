"""Retail transaction intelligence CLI."""

import argparse
import random
from datetime import date, timedelta
from pathlib import Path

from algorithms import kadane, lis_length, sliding_max_sum, two_sum_sorted
from retail import DailySales, DifferenceArray, PrefixSales, rows


def synthetic_rows(days: int = 180, seed: int = 472):
    """Deterministic synthetic retail transactions; not actual customer records."""
    rng = random.Random(seed)
    for i in range(days):
        day = date(2011, 1, 1) + timedelta(days=i)
        if i % 17 == 0:
            continue
        for j in range(rng.randint(8, 24)):
            qty = rng.randint(1, 7)
            cancelled = rng.random() < 0.07
            yield {
                "Invoice": f"{'C' if cancelled else ''}{i:04d}-{j:03d}",
                "StockCode": f"SKU{rng.randrange(100):03d}",
                "Description": "Demo item",
                "Quantity": -qty if cancelled else qty,
                "InvoiceDate": day.isoformat(),
                "Price": f"{rng.randint(1, 70)}.{rng.randrange(100):02d}",
                "Customer ID": "" if j % 9 == 0 else f"SYN{j:03d}",
                "Country": rng.choice(("UK", "France", "Germany")),
            }


def money(pence):
    sign = "-" if pence < 0 else ""
    p = abs(pence)
    return f"{sign}£{p // 100:,}.{p % 100:02d}"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--input", type=Path, help="UCI XLSX or compatible CSV; omit for synthetic demo"
    )
    p.add_argument("--start", type=date.fromisoformat)
    p.add_argument("--end", type=date.fromisoformat, help="inclusive end")
    p.add_argument("--window", type=int, default=7)
    p.add_argument(
        "--daily-target",
        type=int,
        default=100_000,
        help="pence benchmark for Kadane deviations",
    )
    args = p.parse_args()
    try:
        data = DailySales.ingest(rows(args.input) if args.input else synthetic_rows())
        index = PrefixSales(data.values)
        if (
            args.start
            and args.start not in data.dates
            or args.end
            and args.end not in data.dates
        ):
            raise ValueError("query outside dataset calendar")
        lo = data.dates.index(args.start) if args.start else 0
        hi = data.dates.index(args.end) + 1 if args.end else len(data.dates)
        net = index.query(lo, hi)
        start, best = sliding_max_sum(data.values, args.window)
        interval_start, interval_end, gain = kadane(
            [x - args.daily_target for x in data.values]
        )
        adjustments = DifferenceArray(len(data.values))
        adjustments.add(start, start + args.window, 100)
        print(
            "Source:",
            str(args.input) if args.input else "deterministic SYNTHETIC demonstration",
        )
        print(
            f"Rows accepted={data.accepted:,}, rejected={data.rejected:,}, missing customers={data.missing_customer:,}, cancellation flags={data.cancellations:,}"
        )
        print(
            f"Calendar: {data.dates[0]} through {data.dates[-1]} ({len(data.dates)} days)"
        )
        print(
            "Signed net line value:",
            money(net),
            "(scan agrees:",
            index.scan(lo, hi) == net,
            ")",
        )
        print(
            f"Best {args.window}-day period: {data.dates[start]} through {data.dates[start + args.window - 1]} = {money(best)}"
        )
        print(
            f"Best target-deviation interval: {data.dates[interval_start]} through {data.dates[interval_end - 1]} = {money(gain)}"
        )
        print(
            "Strict increasing daily totals subsequence length:",
            lis_length(data.values),
        )
        ranked = sorted(data.values)
        print(
            "Pair summing to min+max value:",
            two_sum_sorted(ranked, ranked[0] + ranked[-1]),
        )
        print(
            f"Country matrix: {len(data.matrix)} x {len(data.countries)}; hypothetical £1/day addition to selected window:",
            money(sum(adjustments.materialize())),
        )
    except (OSError, ValueError, IndexError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
