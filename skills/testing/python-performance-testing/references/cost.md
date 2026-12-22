# Cost

Full example: [../assets/test_cost.py](../assets/test_cost.py).

## Number of queries

```python
def test_recent_orders_sends_few_queries(
    limit: int, engine: Engine, recorder: Recorder, targets: dict[str, Any]
) -> None:
    """The number of queries does not grow with the number of rows."""
    with Session(engine) as session, recorder(engine) as statements:
        rows = recent_orders(session, customer_id=7, limit=limit)

    assert len(rows) == limit
    assert len(statements) <= targets["queries"]["recent_orders"]["statements"]
```

- Run with 1 row and with many: a figure that grows is an N+1.
- Checking only one row never finds it.

## Rows read

```python
def rows_read(engine: Engine, statement: str, parameters: Any) -> float:  # noqa: ANN401
    """Return the table rows that a SELECT reads, also the ones it discards."""
    explain = f"EXPLAIN (ANALYZE, FORMAT JSON) {statement}"  # ANALYZE executes it
    with engine.connect() as connection:
        plan = connection.exec_driver_sql(explain, parameters).scalar_one()
    return sum(
        (node["Actual Rows"] + node.get("Rows Removed by Filter", 0))
        * node["Actual Loops"]
        for node in nodes(plan[0]["Plan"])
        if "Relation Name" in node
    )
```

- Looking for `Seq Scan` is not enough: without its index, a query can walk the primary key and discard thousands of rows, and it appears as an index scan.
- `EXPLAIN ANALYZE` **executes** the statement. Only for `SELECT`; for changes, inside a transaction that is rolled back.
- Choose a typical customer and the largest one.
- Another engine: MySQL has `EXPLAIN ANALYZE`; in MongoDB compare `totalDocsExamined` with `nReturned`.

## Other costs that do not depend on the machine

| Problem | Check |
| --- | --- |
| Calls to another service in a loop | Count the requests to the local server |
| Response too large | Size in bytes with the maximum page |
| List without a limit | The largest page has a maximum |
| Cache not used | Second call sends no query |
| Whole file in memory | Peak of `tracemalloc` with a small and a large file: it must not grow with the size |
