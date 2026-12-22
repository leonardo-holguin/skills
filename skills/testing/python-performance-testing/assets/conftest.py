"""Fixtures of the performance tests only: the real engine with production volume."""

import tomllib
from collections.abc import Callable, Generator, Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Connection, Engine, create_engine, event, text
from testcontainers.community.postgres import PostgresContainer

from shop.orders import Base

type Statements = list[tuple[str, Any]]
type Recorder = Callable[[Engine], AbstractContextManager[Statements]]


@pytest.fixture(scope="session")
def targets() -> dict[str, Any]:
    """Return the approved targets."""
    path = Path(__file__).with_name("targets.toml")
    return tomllib.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def engine(targets: dict[str, Any]) -> Iterator[Engine]:
    """Database with the approved volume; the server creates the rows, in seconds."""
    with PostgresContainer("postgres:17-alpine", driver="psycopg") as postgres:
        engine = create_engine(postgres.get_connection_url())
        Base.metadata.create_all(engine)
        with engine.begin() as connection:
            fill(connection, targets["data"])
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as raw:
            raw.execute(text("VACUUM ANALYZE"))  # Without it, plans are not realistic
        yield engine
        engine.dispose()


def fill(connection: Connection, data: dict[str, int]) -> None:
    """Insert orders and items for every customer."""
    connection.execute(
        text(
            "INSERT INTO orders (id, customer_id) "
            "SELECT n, 1 + n % :customers FROM generate_series(1, :orders) n"
        ),
        data,
    )
    connection.execute(
        text(
            "INSERT INTO items (id, order_id, cents) "
            "SELECT n, 1 + n % :orders, 100 "
            "FROM generate_series(1, :orders * :items_per_order) n"
        ),
        data,
    )


@contextmanager
def record(engine: Engine) -> Generator[Statements]:
    """Collect the statements that the block sends to the database."""
    statements: Statements = []

    def add(
        _connection: object,
        _cursor: object,
        statement: str,
        parameters: object,
        _context: object,
        _many: object,
    ) -> None:
        statements.append((statement, parameters))

    event.listen(engine, "before_cursor_execute", add)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", add)


@pytest.fixture
def recorder() -> Recorder:
    """Return the function that records statements."""
    return record
