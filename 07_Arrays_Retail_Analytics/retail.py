"""Load transactions and build daily and country-by-day arrays."""

import csv
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Decimal, DecimalException, localcontext
from pathlib import Path

FIELDS = (
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
)
ALIASES = {"InvoiceNo": "Invoice", "UnitPrice": "Price", "CustomerID": "Customer ID"}


@dataclass(frozen=True)
class Transaction:
    invoice: str
    stock: str
    quantity: int
    day: date
    line_pence: int
    customer: str | None
    country: str

    @property
    def cancellation(self) -> bool:
        return self.invoice.upper().startswith("C")


def parse(raw: dict) -> Transaction:
    row = {ALIASES.get(k, k): v for k, v in raw.items()}
    try:
        if None in raw or len(row) != len(raw):
            raise ValueError("unexpected or ambiguous transaction fields")
        inv = str(row["Invoice"] or "").strip()
        stock = str(row["StockCode"] or "").strip()
        country = str(row["Country"] or "").strip()
        q = Decimal(str(row["Quantity"]))
        price = Decimal(str(row["Price"]))
        dt = row["InvoiceDate"]
        if (
            not inv
            or not stock
            or not country
            or not q.is_finite()
            or not price.is_finite()
            or q != q.to_integral_value()
        ):
            raise ValueError("invalid identification, quantity or price")
        if isinstance(dt, datetime):
            day = dt.date()
        elif isinstance(dt, date):
            day = dt
        else:
            try:
                day = datetime.fromisoformat(str(dt)).date()
            except ValueError:
                day = datetime.strptime(str(dt), "%m/%d/%Y %H:%M").date()
        # Keep source sign even for cancellation-prefixed invoices; round only final line value.
        # Increase precision for long fractional inputs so an intermediate
        # rounded product cannot turn a near-half-penny into a false tie.
        with localcontext() as context:
            context.prec = max(
                context.prec,
                len(q.as_tuple().digits) + len(price.as_tuple().digits) + 2,
            )
            amount = int(
                (q * price * 100).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN)
            )
        cust = row.get("Customer ID")
        return Transaction(
            inv,
            stock,
            int(q),
            day,
            amount,
            str(cust).strip() if cust is not None and str(cust).strip() else None,
            country,
        )
    except (KeyError, ValueError, DecimalException, OverflowError, TypeError) as exc:
        raise ValueError(f"invalid transaction: {exc}") from exc


def validate_header(header, source: str) -> None:
    keys = [ALIASES.get(k, k) for k in header if k is not None]
    if len(keys) != len(set(keys)) or not set(FIELDS).issubset(keys):
        raise ValueError(f"unexpected or ambiguous schema: {source}")


def rows(path: Path) -> Iterable[dict]:
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            validate_header(reader.fieldnames or [], "CSV")
            yield from reader
    elif path.suffix.lower() == ".xlsx":
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ValueError(
                "XLSX requires optional dependency: pip install openpyxl"
            ) from exc
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            for sheet in book.worksheets:
                it = sheet.iter_rows(values_only=True)
                header = next(it, None)
                if header is None:
                    continue
                validate_header(header, sheet.title)
                for values in it:
                    if any(v is not None for v in values):
                        yield {
                            key: value
                            for key, value in zip(header, values, strict=False)
                            if key is not None or value is not None
                        }
        finally:
            book.close()
    else:
        raise ValueError("use .csv or .xlsx")


@dataclass
class DailySales:
    dates: tuple[date, ...]
    values: list[int]
    countries: tuple[str, ...]
    matrix: list[list[int]]
    accepted: int
    rejected: int
    missing_customer: int
    cancellations: int

    @classmethod
    def ingest(cls, source: Iterable[dict], max_days: int = 3660):
        totals = defaultdict(int)
        by_country = defaultdict(int)
        countries = set()
        accepted = rejected = missing = cancellations = 0
        for raw in source:
            try:
                tx = parse(raw)
            except ValueError:
                rejected += 1
                continue
            accepted += 1
            missing += tx.customer is None
            cancellations += tx.cancellation
            totals[tx.day] += tx.line_pence
            countries.add(tx.country)
            by_country[tx.day, tx.country] += tx.line_pence
        if not totals:
            raise ValueError("no valid transaction data")
        first, last = min(totals), max(totals)
        count = (last - first).days + 1
        if count > max_days:
            raise ValueError(f"calendar range exceeds {max_days} days")
        dates = tuple(first + timedelta(days=i) for i in range(count))
        cs = tuple(sorted(countries))
        return cls(
            dates,
            [totals[d] for d in dates],
            cs,
            [[by_country[d, c] for c in cs] for d in dates],
            accepted,
            rejected,
            missing,
            cancellations,
        )


class PrefixSales:
    def __init__(self, values: Iterable[int]):
        self.values = tuple(values)  # fixed-size immutable snapshot
        self.prefix = [0]
        for x in self.values:
            self.prefix.append(self.prefix[-1] + x)

    def _range(self, start, end):
        if not 0 <= start <= end <= len(self.values):
            raise IndexError("invalid half-open interval")

    def scan(self, start, end):
        self._range(start, end)
        return sum(self.values[i] for i in range(start, end))

    def query(self, start, end):
        self._range(start, end)
        return self.prefix[end] - self.prefix[start]


class DifferenceArray:
    """Static-size calendar with O(1) half-open batch adjustments."""

    def __init__(self, n: int):
        if n < 0:
            raise ValueError(n)
        self.diff = [0] * (n + 1)

    def add(self, start, end, delta):
        if not 0 <= start <= end < len(self.diff):
            raise IndexError("invalid interval")
        self.diff[start] += delta
        self.diff[end] -= delta

    def materialize(self):
        total = 0
        out = []
        for x in self.diff[:-1]:
            total += x
            out.append(total)
        return out


class DynamicDifferenceArray(DifferenceArray):
    """Grow calendar without leaking ended adjustments into newly appended days."""

    def extend(self, days: int):
        if days < 0:
            raise ValueError(days)
        self.diff.extend([0] * days)
