---
name: python-error-handling
description: Error handling, logging and resilience for Python services, libraries and CLIs - exception hierarchies, raising, catching and translating errors, structured logging with context and redaction, timeouts and retries with tenacity. Use when designing exceptions, writing or reviewing try/except blocks, setting up or fixing logging, calling networks or external services, adding retries, timeouts or backoff, debugging swallowed or duplicated errors, or when logs or error messages show passwords, tokens or personal data.
license: MIT
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Error Handling

Make failures explicit, handled once in the right place, and diagnosable from the logs.

## Scope

- Apply rules only to code you write or modify; never change the exceptions of a public API without approval.
- Detect existing conventions first: base exceptions, logging setup, `structlog`, `loguru`, `tenacity`, `stamina`, `backoff`. Use what the project has.
- Nothing present: stdlib `logging` for logs, `tenacity` for retries.
- Do not add metrics or tracing unless asked.

## Designing Exceptions

- One base exception per package (`class BillingError(Exception)`); all custom exceptions inherit from it.
- Add a subclass only when a caller would handle it differently.
- Names end in `Error`. Build the message inside the class and expose data as attributes.
- Domain exceptions never contain transport details (HTTP status, exit codes).
- Programming errors use built-ins (`ValueError`, `TypeError`); do not wrap them.
- Expected absence returns `T | None`; a broken contract raises. Do not introduce `Result` types unless the project uses them.
- Never use `assert` for runtime validation; `python -O` removes it.

Hierarchy, translation and pickling: [references/exception-design.md](references/exception-design.md).

## Catching and Raising

- Catch only to recover, translate or add context. Otherwise let it propagate.
- Catch specific exceptions with a minimal `try` body; put the success path in `else`.
- `except Exception` only at a boundary (see below). Never bare `except:`; never catch `BaseException` without re-raising.
- Translate third-party exceptions in the adapter that calls the library: `raise DomainError(...) from exc`.
- Use `from None` only to hide a cause that is irrelevant or leaks sensitive data.
- Only context missing: `exc.add_note(...)` and bare `raise`.
- Intentional ignore: `contextlib.suppress(SpecificError)` with a comment explaining why.
- Async: always re-raise `asyncio.CancelledError` after cleanup; handle `TaskGroup` failures with `except*`.

## Boundaries

Unhandled errors are caught, logged and converted exactly once, at the boundary:

| Boundary | Expected error (package base) | Unexpected error (`Exception`) |
| --- | --- | --- |
| HTTP API | Map to 4xx/5xx in one central handler | Log traceback, generic 500 without internals |
| Worker / consumer | Retry if transient, else dead-letter | Log traceback, dead-letter; keep the loop alive |
| CLI | Message to stderr, non-zero exit code | Log traceback, exit code 1 |
| Library | Raise to the caller | Raise to the caller |

## Logging

- **Log or raise, never both.** Whoever handles the error logs it.
- `logger = logging.getLogger(__name__)` per module; never log through the root logger.
- Configure logging once, in the entry point. Libraries never configure it; they only add a `NullHandler` to their top-level logger.
- Unexpected errors: `logger.exception("...")` inside `except`; do not interpolate the exception into the message.
- Constant messages with lazy arguments or `extra`; never f-strings.
- Never log secrets, tokens, personal data or full payloads. Redaction is a safety net, not a permission.
- Services: JSON to stdout, with a request/job id from `contextvars`. CLIs: text to stderr; stdout is for output.

| Level | Use for |
| --- | --- |
| `DEBUG` | Diagnostic detail, off in production |
| `INFO` | Business or lifecycle events |
| `WARNING` | Anomaly already handled (retry, fallback) |
| `ERROR` | Operation failed; someone should look |
| `CRITICAL` | Process cannot continue |

No logging setup: copy [assets/logging_config.py](assets/logging_config.py) into the project and call `configure_logging()` in the entry point. Details: [references/logging.md](references/logging.md).

## Resilience

- Explicit timeout on every network, database and subprocess call.
- Retry only transient failures of idempotent operations; never validation, authentication or programming errors.
- Exponential backoff with jitter, bounded by attempts **and** total time.
- Retry in one layer only; check whether the client library already retries.

Load [references/resilience.md](references/resilience.md) when adding timeouts, retries or fallbacks.

## Workflow

### Writing code

1. Detect conventions (see Scope) and identify the boundary of the code path.
2. For each external call, list how it fails; decide: recover, translate or propagate.
3. Test every handled failure: exception type, attributes, `__cause__` when translated, and the boundary's output.
4. Run the project's linter. In Ruff the relevant rules are `BLE`, `B`, `TRY`, `EM`, `G`, `LOG`, `S110`, `S112`.

### Reviewing code

Report with `file:line` and a fix, in this order:

1. Swallowed errors: `except: pass`, broad catches outside boundaries, lost `CancelledError`.
2. Leaks: secrets in logs, internals in user-facing errors.
3. Missing timeouts; unbounded, nested or non-idempotent retries.
4. Lost cause: `raise` inside `except` without `from`.
5. Duplicate logging of the same failure.
