# Testing

| Target | Test with |
| --- | --- |
| Handler logic | Real database, envelope built in the test |
| Outbox | Real database and a recording publisher |
| Broker adapter | Local broker container; `moto` or LocalStack for AWS |
| Contracts | Stored sample JSON per version, in producer and consumer |
| Whole flow | One test per critical flow in a deployed environment |

Every consumer has these tests:

```python
def test_duplicate_event_has_one_effect(factory: Factory) -> None:
    body = OrderPlaced(order_id=1, total_cents=100).to_envelope("c1").model_dump_json()

    consume(factory, body)
    consume(factory, body)

    assert invoice_count(factory) == 1


def test_failed_handler_can_be_retried(factory: Factory) -> None:
    envelope = OrderPlaced(order_id=1, total_cents=100).to_envelope("c1")
    broken = envelope.model_copy(update={"data": {}})

    with pytest.raises(ValueError, match="order_id"):
        consume(factory, broken.model_dump_json())
    consume(factory, envelope.model_dump_json())  # Same id: not marked as processed

    assert invoice_count(factory) == 1
```

Also test:

- The event and the change are saved together, and a failed publish stays pending.
- A message that always fails reaches the DLQ.
- Lambda returns only the failed records.

- Never `sleep` in tests: call `relay_outbox` and `poll_once` directly. In deployed environments, poll with a deadline.
- `moto` does not check IAM, queue policies or real timing.
