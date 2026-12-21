# Transactions

The use case decides when to commit; the adapter knows how.

## Choose

| Situation | Approach |
| --- | --- |
| Single write without a previous read | Repository method that is its own transaction |
| Read, modify, save | Unit of Work |
| Several repositories, all or nothing | Unit of Work |
| Read only | Query port; no Unit of Work |

## Unit of Work

Port:

```python
class UnitOfWork(Protocol):
    @property
    def orders(self) -> OrderRepository: ...
    def commit(self) -> None: ...
    def __enter__(self) -> Self: ...
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...


type UnitOfWorkFactory = Callable[[], UnitOfWork]
```

Use case:

```python
class ConfirmOrder:
    def __init__(self, uow_factory: UnitOfWorkFactory, notifier: OrderNotifier) -> None:
        self._uow_factory = uow_factory
        self._notifier = notifier

    def execute(self, order_id: str) -> int:
        with self._uow_factory() as uow:
            order = uow.orders.get(order_id)
            if order is None:
                raise OrderNotFoundError(order_id)
            order.confirm()
            uow.orders.save(order)
            uow.commit()
        # After commit, outside the transaction
        self._notifier.order_confirmed(order.id)
        return order.total_cents
```

- Inject a **factory**, not an instance: use cases are shared across requests and a session is not.
- Leaving the block without `commit()` rolls back. Never auto-commit in `__exit__`.
- Declare port attributes as `@property`: a plain mutable attribute is invariant and type checkers reject the concrete repository.
- Repositories obtained from a Unit of Work never commit.
- One aggregate per transaction when possible.

## Concurrency

Read-modify-save loses updates unless protected. Pick one per aggregate:

- Pessimistic: `SELECT ... FOR UPDATE` in `get` (short transactions, high contention).
- Optimistic: a version column checked on save; translate the conflict into an application error.

## External effects

- No network calls inside the block: they hold locks and cannot be rolled back.
- Notify after commit. A crash in between loses the message; if that is unacceptable, write it to an outbox table in the same transaction and deliver it from a worker.
- External call needed before saving (a payment): save a pending state and commit, call with an idempotency key, then save the result in a second transaction.
