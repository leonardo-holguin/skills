# Exception Design

Docstrings omitted for brevity.

## Hierarchy

```python
class BillingError(Exception): ...

class InvoiceNotFoundError(BillingError):
    def __init__(self, invoice_id: str) -> None:
        super().__init__(invoice_id)
        self.invoice_id = invoice_id

    def __str__(self) -> str:
        return f"Invoice {self.invoice_id} not found"

class PaymentGatewayError(BillingError): ...
class PaymentGatewayUnavailableError(PaymentGatewayError): ...  # Transient: callers may retry
```

- Keep the hierarchy at two or three levels.
- Express "retryable" as a type, not by parsing messages.

## Pickling

Exceptions cross process boundaries (`ProcessPoolExecutor`, `multiprocessing`, some task queues) by calling `cls(*self.args)`. Pass the same positional arguments to `super().__init__()` and build the text in `__str__`.

```python
# Bad: unpickling calls LimitError("5 exceeds 3") and raises TypeError
class LimitError(BillingError):
    def __init__(self, value: int, limit: int) -> None:
        super().__init__(f"{value} exceeds {limit}")

# Good
class LimitError(BillingError):
    def __init__(self, value: int, limit: int) -> None:
        super().__init__(value, limit)
        self.value = value
        self.limit = limit

    def __str__(self) -> str:
        return f"{self.value} exceeds {self.limit}"
```

Keyword-only `__init__` parameters also break unpickling.

## Translation in adapters

```python
# Bad: httpx leaks into the domain, broad catch, cause lost
try:
    response = client.post(url, json=payload)
    return Receipt(**response.json())
except Exception:
    raise PaymentGatewayError("failed")

# Good
try:
    response = client.post(url, json=payload)
    response.raise_for_status()
except httpx.TransportError as exc:
    raise PaymentGatewayUnavailableError from exc
except httpx.HTTPStatusError as exc:
    raise PaymentGatewayError from exc
return parse_receipt(response)
```

## Adding context

```python
for line_number, row in enumerate(rows, start=1):
    try:
        parse(row)
    except ValueError as exc:
        exc.add_note(f"line {line_number}")
        raise
```

## Exception groups

```python
try:
    async with asyncio.TaskGroup() as tg:
        tg.create_task(sync_users())
        tg.create_task(sync_orders())
except* PaymentGatewayError as group:
    logger.warning("Sync incomplete", extra={"failures": len(group.exceptions)})
```

- Unmatched exceptions in the group keep propagating.
- `group.exceptions` may contain nested groups.
- Do not raise groups from an API that callers expect to raise single exceptions.

## Cancellation

```python
try:
    await consume(queue)
except asyncio.CancelledError:
    await flush()
    raise
```

`except Exception` does not catch `CancelledError`; bare `except:` and `except BaseException` do.

## Boundaries

### CLI

```python
def main() -> int:
    configure_logging(json_output=False, stream="stderr")
    try:
        run()
    except BillingError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    except KeyboardInterrupt:
        return 130
    except Exception:
        logger.exception("Unhandled error")
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

### Worker

```python
for message in consumer:
    try:
        handle(message)
    except PaymentGatewayUnavailableError:
        logger.warning("Requeued", extra={"message_id": message.id})
        message.requeue()  # Bounded by the broker's delivery limit
    except Exception:
        logger.exception("Dead-lettered", extra={"message_id": message.id})
        message.dead_letter()
    else:
        message.ack()
```

### HTTP

- Register one handler per base exception in the framework; keep the exception-to-status mapping there.
- Return a stable error code and the request id; never `str(exc)` of an unexpected exception.

## Testing

```python
def test_unavailable_gateway_is_translated(gateway: Gateway) -> None:
    with pytest.raises(PaymentGatewayUnavailableError) as exc_info:
        gateway.charge(ORDER)
    assert isinstance(exc_info.value.__cause__, httpx.TransportError)
```

- Assert type and attributes, not full message text.
- Never `pytest.raises(Exception)`.
