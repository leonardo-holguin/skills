# Testing

| Layer | Test with | Never |
| --- | --- | --- |
| Domain | Plain unit tests | Mocks |
| Use cases | In-memory fakes | `mock.patch`, database |
| Outbound adapters | Real infrastructure (test container, HTTP stub server) | Mocked `Session` or client |
| Inbound adapters | Framework test client | Asserting business rules again |
| Whole application | A few end-to-end tests through `bootstrap` | Covering every branch |

## Fakes

```python
class InMemoryOrderRepository:
    def __init__(self, rows: dict[str, Order]) -> None:
        self._rows = rows

    def get(self, order_id: str) -> Order | None:
        return deepcopy(self._rows.get(order_id))

    def save(self, order: Order) -> None:
        self._rows[order.id] = deepcopy(order)


class InMemoryUnitOfWork:
    def __init__(self, store: dict[str, Order]) -> None:
        self._store = store
        self._pending = deepcopy(store)
        self.orders = InMemoryOrderRepository(self._pending)

    def commit(self) -> None:
        self._store.update(deepcopy(self._pending))

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...


class RecordingNotifier:
    def __init__(self) -> None:
        self.confirmed: list[str] = []

    def order_confirmed(self, order_id: str) -> None:
        self.confirmed.append(order_id)
```

Copy on read and write: otherwise a test passes even when the use case forgets `save` or `commit`.

## Use case

```python
def test_confirms_and_notifies() -> None:
    store = {"o1": Order("o1", [OrderLine("sku", 2, 500)])}
    notifier = RecordingNotifier()

    total = ConfirmOrder(lambda: InMemoryUnitOfWork(store), notifier).execute("o1")

    assert total == 1000
    assert store["o1"].status is OrderStatus.CONFIRMED
    assert notifier.confirmed == ["o1"]
```

## Contract tests

Run the same tests against the fake and the real adapter, so the fake cannot drift:

```python
@pytest.fixture(params=["memory", "sql"])
def uow_factory(request: pytest.FixtureRequest, tmp_path: Path) -> UnitOfWorkFactory:
    if request.param == "memory":
        store: dict[str, Order] = {}
        return lambda: InMemoryUnitOfWork(store)
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(engine)
    return lambda: SqlUnitOfWork(session_factory)


def test_committed_order_is_equal_when_reloaded(uow_factory: UnitOfWorkFactory) -> None:
    with uow_factory() as uow:
        uow.orders.save(ORDER)
        uow.commit()
    with uow_factory() as uow:
        assert uow.orders.get("o1") == ORDER


def test_uncommitted_changes_are_discarded(uow_factory: UnitOfWorkFactory) -> None:
    with uow_factory() as uow:
        uow.orders.save(ORDER)
    with uow_factory() as uow:
        assert uow.orders.get("o1") is None
```

SQLite is shown for brevity: use the production database engine, since locks, types and constraints differ.
