# Resilience

## Timeouts

- `requests`, `urllib.request`, `subprocess.run` and sockets wait forever by default; always pass `timeout`.
- `httpx` defaults to 5 s; set it explicitly per client.
- Async: bound a whole operation with `async with asyncio.timeout(seconds):`.
- Database: set connect, pool and statement timeouts.
- An inner timeout must be shorter than its caller's. Total retry time must fit in the caller's deadline.

## What to retry

| Failure | Retry |
| --- | --- |
| Connection error, timeout | Yes, if idempotent |
| 408, 429, 502, 503, 504 | Yes, if idempotent; honor `Retry-After` |
| 500 | Only if the service documents it as transient |
| Other 4xx, validation, authentication | No |
| Database deadlock, serialization failure | Yes, the whole transaction |

A timeout does not mean the operation failed: the server may have completed it. For non-idempotent operations (payments, emails), send an idempotency key stable across attempts, or do not retry.

## tenacity

```python
@retry(
    retry=retry_if_exception_type(PaymentGatewayUnavailableError),
    wait=wait_random_exponential(multiplier=0.5, max=10),
    stop=stop_after_attempt(4) | stop_after_delay(30),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def charge(order: Order, *, idempotency_key: str) -> Receipt: ...
```

- Always set `retry`, `wait` and `stop`: by default tenacity retries every `Exception`, forever, without waiting.
- `reraise=True` raises the original error instead of `RetryError`.
- `stop_after_delay` is checked between attempts; it does not interrupt a running one. Keep per-call timeouts.
- Works on `async def` unchanged.
- Generate the idempotency key outside the decorated function.
- Decorate the adapter method, not the business logic.

Disable waiting in tests:

```python
charge.retry.wait = wait_none()
```

## Nested retries

Three layers with 3 attempts each make 27 calls. Before adding a retry, check the SDK (`boto3`, `urllib3.Retry`, cloud clients), the task queue and the caller.

## Fallbacks

- Fall back (cache, default) only when a degraded result is acceptable to the caller; log at `WARNING`.
- Never return an empty value that looks like a valid result.
- Circuit breakers: only on request, or when a failing dependency exhausts shared resources.
