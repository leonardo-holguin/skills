# Reliability

Helpers from `assets/messaging.py`. Docstrings omitted for brevity.

## Outbox

```python
def place_order(session: Session, *, total_cents: int, correlation_id: str) -> int:
    order = Order(total_cents=total_cents)
    session.add(order)
    session.flush()  # Assigns the id
    event = OrderPlaced(order_id=order.id, total_cents=total_cents)
    add_to_outbox(session, event.to_envelope(correlation_id))
    session.commit()  # Order and event, or neither
    return order.id
```

`relay_outbox(session_factory, publisher)` publishes pending rows:

- Run it in a loop in its own process or on a schedule; the interval is the added latency.
- Concurrent relays are safe (`SKIP LOCKED`) but do not preserve order.
- It stops at the first failure and retries on the next run. Alert on the age of the oldest pending row.
- Delete published rows periodically.
- High volume: change data capture (Debezium, DynamoDB Streams) instead of polling.

## Idempotent consumer

```python
def create_invoice(session: Session, envelope: Envelope) -> None:
    event = OrderPlaced.model_validate(envelope.data)
    session.add(Invoice(order_id=event.order_id, total_cents=event.total_cents))


def consume(session_factory: sessionmaker[Session], body: str) -> None:
    envelope = Envelope.model_validate_json(body)
    match envelope.type, envelope.version:
        case "order.placed", 1:
            handle_once(session_factory, "billing", envelope, create_invoice)
        case _:
            raise UnsupportedEventError(envelope.type, envelope.version)
```

- `handle_once` inserts `(consumer, event_id)` and runs the handler in one transaction: both are saved, or neither.
- The handler must not commit or open another session.
- Retain processed ids longer than the longest possible redelivery, including DLQ replays.
- Naturally idempotent effects (set a status, upsert by key) do not need the table.

Handlers with external effects:

| Effect | Approach |
| --- | --- |
| API with idempotency keys | Send the event id as key |
| API without them | Store the intent, call, store the result; check the remote state before retrying |
| Email or notification | Accept rare duplicates |

## Retries

- Let the broker redeliver; no long `sleep` or retry loops inside a consumer.
- Short in-process retries only for brief network failures, within the visibility timeout.
- Permanent errors (invalid schema) also end in the DLQ: wasted retries are cheaper than a lost message.
- Dependency down for long: stop consuming instead of draining the queue into the DLQ.

## Stale and out-of-order events

```python
session.execute(
    update(Stock)
    .where(Stock.sku == event.sku, Stock.version < event.version)
    .values(quantity=event.quantity, version=event.version)
)  # Zero rows updated: a newer event was already applied
```

Requires the row to exist; otherwise use an upsert with the same condition.
