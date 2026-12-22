"""Work that the code requests: the same on every machine, so it blocks every change."""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager
from typing import Any

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from shop.orders import recent_orders

pytestmark = pytest.mark.essential

type Recorder = Callable[[Engine], AbstractContextManager[list[tuple[str, Any]]]]


@pytest.mark.parametrize("limit", [1, 50])
def test_recent_orders_sends_few_queries(
    limit: int, engine: Engine, recorder: Recorder, targets: dict[str, Any]
) -> None:
    """The number of queries does not grow with the number of rows."""
    with Session(engine) as session, recorder(engine) as statements:
        rows = recent_orders(session, customer_id=7, limit=limit)

    assert len(rows) == limit
    assert len(statements) <= targets["queries"]["recent_orders"]["statements"]


def test_recent_orders_reads_few_rows(
    engine: Engine, recorder: Recorder, targets: dict[str, Any]
) -> None:
    """The database does not read rows that it then discards."""
    with Session(engine) as session, recorder(engine) as statements:
        recent_orders(session, customer_id=7)

    read = sum(rows_read(engine, *sent) for sent in statements)
    assert read <= targets["queries"]["recent_orders"]["rows_read"]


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


def nodes(plan: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Walk an execution plan."""
    yield plan
    for child in plan.get("Plans", []):
        yield from nodes(child)
