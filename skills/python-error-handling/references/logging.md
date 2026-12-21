# Logging

## Log or raise

```python
# Bad: same traceback logged at every layer
except httpx.TransportError as exc:
    logger.exception("Gateway failed")
    raise PaymentGatewayUnavailableError from exc

# Good: translate here, log at the boundary
except httpx.TransportError as exc:
    raise PaymentGatewayUnavailableError from exc
```

## Messages

```python
# Bad: unique message per event, always formatted, exception text duplicated
logger.error(f"Charge failed for {order.id}: {exc}")

# Good: groupable message, queryable field, traceback included
logger.exception("Charge failed", extra={"order_id": order.id})
```

- `extra` keys must not collide with `LogRecord` attributes (`name`, `args`, `msg`, `message`, `module`, `filename`, `process`...): `KeyError` at runtime.
- Text formatters drop `extra` fields unless the format names them; the bundled config prints them only in JSON mode. For text logs, put key values in the message: `logger.info("Charged order %s", order_id)`.
- Guard expensive arguments with `logger.isEnabledFor(logging.DEBUG)`.

## Bundled configuration

`assets/logging_config.py` provides:

| Symbol | Purpose |
| --- | --- |
| `configure_logging(level, json_output, stream)` | Configure the root logger; call once at startup |
| `log_context(request_id)` | Context manager binding the id to all logs inside, across `await` |
| `JsonFormatter` | One JSON object per line, including `extra` and traceback |
| `SENSITIVE_KEYS` | `extra` keys whose value is redacted, nested mappings included; extend per project |

```python
with log_context(request_id=request.headers.get("X-Request-ID") or str(uuid4())):
    handle(request)
```

- Redaction covers `extra` keys only, not message text or tracebacks.
- Validate length and charset of ids received from clients.
- New threads start with an empty context: run work with `contextvars.copy_context().run(...)`. `asyncio` tasks and `asyncio.to_thread` copy it automatically.

## Configuration rules

- Use `dictConfig` with `disable_existing_loggers: False`; the default silences loggers created at import.
- Attach filters to handlers: filters on a logger do not apply to records from child loggers.
- Set noisy third-party loggers (`httpx`, `botocore`) to `WARNING` in the config, not in modules.
- Level comes from an environment variable read in the entry point.
- Services write to stdout; rotation and shipping belong to the platform.
- Blocking handlers (network, slow disk) in async services: put them behind `QueueHandler`/`QueueListener`, with context filters on the `QueueHandler`.

## Libraries

```python
# <package>/__init__.py
logging.getLogger(__name__).addHandler(logging.NullHandler())
```

## Existing structlog or loguru

- Keep it; apply the same level, redaction and log-or-raise rules.
- structlog: bind context with `structlog.contextvars.bind_contextvars`; clear it at the start of each request.
- loguru: disable `diagnose` in production; it prints variable values in tracebacks.

## Testing

```python
def test_failure_is_logged_once(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR):
        process(BAD_MESSAGE)
    assert [r.getMessage() for r in caplog.records] == ["Dead-lettered"]
```

Test logs only when they are part of the contract (boundaries, audit).
