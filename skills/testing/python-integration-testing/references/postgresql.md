# PostgreSQL with SQLAlchemy and Alembic

## Stored state and constraints

```python
def test_created_order_is_stored(session: Session) -> None:
    """BR-01: a created order can be read back."""
    create_order(session, "A-1")

    session.expire_all()  # Force a read from the database
    assert session.scalars(select(Order.reference)).all() == ["A-1"]


def test_repeated_reference_is_rejected(session: Session) -> None:
    """BR-02: the database constraint becomes a domain error."""
    create_order(session, "A-1")

    with pytest.raises(DuplicateReferenceError):
        create_order(session, "A-1")
```

## Concurrency

Needs real commits, one session per thread and a forced overlap. Starting two threads together is not enough: one usually finishes before the other reads, and the test passes without any lock.

```python
@pytest.fixture
def overlapping_reads(committed_engine: Engine) -> Iterator[None]:
    """Pause each reader until the other has read too, or until it is blocked."""
    both_have_read = Barrier(2)

    def pause(*args: object) -> None:
        if str(args[2]).startswith("SELECT"):  # args[2] is the statement
            with suppress(BrokenBarrierError):
                both_have_read.wait(timeout=0.5)

    event.listen(committed_engine, "after_cursor_execute", pause)
    yield
    event.remove(committed_engine, "after_cursor_execute", pause)


@pytest.mark.usefixtures("overlapping_reads")
def test_last_unit_is_sold_once(committed_engine: Engine) -> None:
    """BR-03: two simultaneous reservations cannot take the same unit."""
    with Session(committed_engine) as session, session.begin():
        session.add(Stock(sku="mug", units=1))

    def attempt(_: int) -> bool:
        with Session(committed_engine) as session:
            try:
                reserve(session, "mug", 1)
            except OutOfStockError:
                return False
            return True

    with ThreadPoolExecutor(2) as pool:
        sold = list(pool.map(attempt, range(2)))

    assert sorted(sold) == [False, True]
```

- With the lock, the second reader is blocked and the pause ends after half a second. Without it, both read the same value and the test fails.
- Prove it: remove `with_for_update()` (or the atomic `UPDATE`) in a temporary copy, run the test ten times, and expect ten failures.
- Use a time limit in every wait, so that a deadlock fails instead of hanging.

## Migrations

```python
@pytest.mark.usefixtures("engine")
def test_models_match_migrations(alembic_config: Config) -> None:
    """Every model change has its migration."""
    command.check(alembic_config)
```

- The `engine` fixture runs `upgrade head` on an empty database, so every run tests the migrations.
- `command.check` does not detect everything: changes in `CHECK` constraints and some server defaults need a review.
- Migration that transforms data: upgrade to the previous revision, insert old rows, upgrade, check the result. Use a separate database.
- `env.py` must read `sqlalchemy.url` from the configuration object, not only from the environment.

## Async

- `create_async_engine` and `AsyncSession` accept the same `join_transaction_mode`.
- Engine and tests must share the event loop: set the session loop scope in `pytest-asyncio`, or create the engine per test with `NullPool`.

## Application with FastAPI

Override the session dependency with the `session` fixture to test routes on the real database. Code that opens its own session ignores the override: use `committed_engine`.
