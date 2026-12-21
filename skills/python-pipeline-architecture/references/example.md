# Example

Daily totals from a CSV file. Docstrings omitted for brevity.

## Contracts: `records.py`

```python
class Sale(BaseModel):
    model_config = ConfigDict(frozen=True)

    order_id: int
    sold_on: date
    sku: str = Field(min_length=1)
    amount_cents: int = Field(ge=0)


@dataclass(frozen=True, slots=True)
class Rejected:
    line: int
    reason: str


@dataclass(frozen=True, slots=True)
class DailyTotal:
    day: date
    sku: str
    amount_cents: int
```

## Transformations: `transform.py`

```python
def parse_sales(rows: Iterable[Mapping[str, str]]) -> Iterator[Sale | Rejected]:
    for line, row in enumerate(rows, start=2):  # Line 1 is the header
        try:
            yield Sale.model_validate(row)
        except ValidationError as exc:
            fields = ", ".join(str(e["loc"][0]) for e in exc.errors() if e["loc"])
            yield Rejected(line, f"invalid: {fields}")


def daily_totals(sales: Iterable[Sale]) -> list[DailyTotal]:
    unique = {sale.order_id: sale for sale in sales}  # Sources may repeat rows
    totals = Counter[tuple]()
    for sale in unique.values():
        totals[sale.sold_on, sale.sku] += sale.amount_cents
    return [DailyTotal(day, sku, cents) for (day, sku), cents in sorted(totals.items())]
```

## Load: `load.py`

```python
def replace_day(
    connection: sqlite3.Connection, day: date, totals: Iterable[DailyTotal]
) -> None:
    with connection:  # One transaction: readers never see a half-loaded day
        connection.execute("DELETE FROM daily_totals WHERE day = ?", (day.isoformat(),))
        connection.executemany(
            "INSERT INTO daily_totals (day, sku, amount_cents) VALUES (?, ?, ?)",
            [(t.day.isoformat(), t.sku, t.amount_cents) for t in totals],
        )
```

SQLite is shown for brevity; the pattern is the same in any transactional database.

## Pipeline: `pipeline.py`

```python
class TooManyRejectedError(Exception): ...


@dataclass(frozen=True, slots=True)
class RunReport:
    day: date
    accepted: int
    rejected: tuple[Rejected, ...]


def run(
    source: Path,
    connection: sqlite3.Connection,
    *,
    day: date,
    max_rejected_ratio: float = 0.01,
) -> RunReport:
    sales: list[Sale] = []
    rejected: list[Rejected] = []
    for item in parse_sales(read_rows(source)):
        if isinstance(item, Rejected):
            rejected.append(item)
        elif item.sold_on == day:
            sales.append(item)
        else:
            rejected.append(Rejected(-1, f"order {item.order_id}: outside {day}"))

    total = len(sales) + len(rejected)
    if total == 0 or len(rejected) / total > max_rejected_ratio:
        raise TooManyRejectedError(len(rejected), total)

    replace_day(connection, day, daily_totals(sales))
    return RunReport(day, len(sales), tuple(rejected))
```

This version holds one day in memory. For larger inputs, write chunks to a staging table and swap at the end.

## Tests

```python
def test_rerun_gives_the_same_result(
    tmp_path: Path, connection: sqlite3.Connection
) -> None:
    source = tmp_path / "sales.csv"
    source.write_text(HEADER + "1,2026-01-02,a,5\n2,2026-01-02,a,7\n")

    run(source, connection, day=DAY)
    run(source, connection, day=DAY)

    rows = connection.execute("SELECT * FROM daily_totals").fetchall()
    assert rows == [("2026-01-02", "a", 12)]


def test_bad_input_keeps_previous_data(
    tmp_path: Path, connection: sqlite3.Connection
) -> None:
    source = tmp_path / "sales.csv"
    source.write_text(HEADER + "1,2026-01-02,a,5\n")
    run(source, connection, day=DAY)
    source.write_text(HEADER)  # Empty delivery

    with pytest.raises(TooManyRejectedError):
        run(source, connection, day=DAY)

    assert connection.execute("SELECT count(*) FROM daily_totals").fetchone() == (1,)
```

- Transformations: unit tests with small literal inputs, including nulls, duplicates and time zones.
- Extract and load: the real database engine or file format.
- Do not compare against a full production snapshot; check invariants (totals match, keys unique).
