# Testing

| Target | Test with |
| --- | --- |
| Services | Real database, rollback per test. Most tests live here |
| Named queries | Real database; only non-trivial ones |
| Routes | Test client: status, schema, error mapping; one happy path each |
| Pure calculations | Plain unit tests |
| API clients | HTTP stub server or transport; never the live system |

## Fixtures

Each test runs in an outer transaction that is rolled back; `commit()` inside services only releases a savepoint.

```python
@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        ) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(session: Session) -> TestClient:
    app = create_app("sqlite://")
    app.dependency_overrides[get_session] = lambda: session
    return TestClient(app)
```

- `engine` is a session-scoped fixture: same database engine as production (test container or CI service), schema created once, ideally by the migrations.
- SQLite needs extra event listeners for savepoints and ignores `FOR UPDATE`; avoid it as a stand-in for another engine.
- The test client shares the test's session: call `session.expire_all()` before asserting stored state.

## Service test

```python
def test_confirm_persists_status(session: Session) -> None:
    order = create_order(session, reference="A-1", quantities={"sku": 2})

    confirm_order(session, order.id)

    session.expire_all()  # Force a reload: proves the change reached the database
    assert order.status is OrderStatus.CONFIRMED
```
