---
name: python-integration-testing
description: Write and review Python integration tests with pytest against real services in containers (Testcontainers) - PostgreSQL with SQLAlchemy and Alembic, Redis, MongoDB, AWS SNS, SQS and S3 - and against a local HTTP server for third-party APIs. Covers data isolation, migrations, transactions, concurrency and timeouts. Use when testing queries, repositories, migrations, queues, caches or API clients, setting up Testcontainers, or fixing slow, flaky or order-dependent integration tests.
license: MIT
compatibility: Requires Docker or a compatible container engine, locally and in CI.
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Integration Testing

Check that the project's code and a real service understand each other: queries, constraints, transactions, messages, requests.

## When Not to Use

- Business rules and calculations: unit tests cover them faster and with more cases.
- Complete user flows through the running application: end-to-end tests.
- Testing the library or the service itself (that PostgreSQL stores a row).

## Rules

- Same engine and major version as production. Never SQLite for PostgreSQL, nor an in-memory imitation for Redis or MongoDB.
- Pin image versions; never `latest`.
- Never connect to a shared, staging or production service. Addresses and credentials come from the container; no real credentials in tests.
- Containers have session scope, data has function scope: start once, clean after every test.
- Each test creates the data it needs. No shared seed, no dependence on order.
- Create the schema with the project's migrations, not with `create_all`.
- Do not mock the technology under test. Dependencies outside the test may be replaced.
- Docker not available: fail and say so. Never skip silently, never switch to a mock or to SQLite.
- `pytest` missing or not runnable: stop, show the error and ask. Never write a substitute for it, and never report tests as passing without running them.
- No `sleep`. Wait for a condition with a time limit.
- Expected values come from rules, schemas or the provider's documentation, not from what the code returns.
- Arrange, Act, Assert in three blocks; type hints and a one-line docstring in every test.

## Set up

1. Ask the user to confirm the services, their production versions and that Docker is available locally and in CI.
2. Install in the group of this test type: `pytest`, `pytest-cov`, `testcontainers[...]` with the extras needed, `pytest-httpserver` for HTTP APIs.
3. Copy from [assets/conftest.py](assets/conftest.py) to `tests/integration/conftest.py` only the sections in use. Set image versions and imports.
4. Copy [assets/coverage.toml](assets/coverage.toml) and list the modules that talk to services.
5. Register the project command and run it. The first run downloads images; warn the user.

```toml
[tool.poe.tasks.test-integration]
help = "Integration tests with coverage; needs Docker"
cmd = "pytest tests/integration --cov --cov-config=tests/integration/coverage.toml --cov-report=term-missing"
```

The project has the command `test-integration`. Use its task runner (`just`, `make`, `nox`, `tox`, `hatch`, `poe`); none: `poethepoet`, which also works on Windows. For a single test call `pytest` directly: the command fails below the minimum coverage.

- Import from `testcontainers.community.<service>`; the old `testcontainers.<service>` paths are deprecated.
- Give `PostgresContainer` the project's driver; its default is `psycopg2`.

## Isolation

| Test | Fixture | Cleaning |
| --- | --- | --- |
| Most database tests | `session` | Rollback of an outer transaction; `commit()` in the code releases a savepoint |
| Concurrency, code that opens its own sessions, commit hooks | `committed_engine` | Real commits, then `TRUNCATE` |
| Redis | `redis` | `FLUSHDB` |
| MongoDB | `mongo` | New database per test |
| AWS | `aws` | Emulator reset |

- Call `session.expire_all()` before asserting stored state; otherwise the test reads memory.
- Two connections never see each other's uncommitted data: concurrency tests need `committed_engine`.
- Parallel runs (`pytest-xdist`): each worker starts its own containers. Check memory before enabling it.

## What to test

| Target | Cases |
| --- | --- |
| Queries | Filters, order, limits and empty result, with rows that must **not** appear |
| Constraints | Violation translated to the project's error |
| Transactions | Failure halfway leaves nothing; simultaneous writes keep the rule |
| Migrations | Apply from empty; models and migrations match |
| Queues | Message arrives with the agreed content; duplicate processed once; failure retried |
| Cache | Hit, miss, expiry set |
| HTTP clients | Request sent, each error status, timeout, invalid body |

One successful case and the failures that matter for each operation. Combinations of business rules stay in unit tests.

## References

Load only the ones for the services in use:

- [references/postgresql.md](references/postgresql.md): SQLAlchemy, concurrency, Alembic.
- [references/aws.md](references/aws.md): SNS, SQS, S3 and emulator limits.
- [references/redis-mongodb.md](references/redis-mongodb.md).
- [references/http-apis.md](references/http-apis.md): third-party APIs.
- [references/ci.md](references/ci.md): pipelines, speed, unstable tests.

## Workflow

1. Read the project's test structure and conventions; they win.
2. List the operations that cross to a service and the rules behind them. Ask about unclear results.
3. Set up the missing services with the user's approval.
4. Write one test per behavior and run it alone, then the suite twice.
5. Constraints, locks, expiry and retries: remove the protection in a temporary copy and confirm that the test fails.
6. A failure: decide whether the code is wrong (report the bug), the test is wrong or the rule is unclear (ask). Never adjust the expected value to pass.

Finish with: services and versions used, behaviors covered, coverage reached, duration of the suite, bugs found and what the tests cannot prove.

## Coverage: 90%

- 90% of lines and branches, only over repositories, clients, queues and caches. Business logic counts in unit tests.
- Every module in the `omit` list of the unit tests appears in `source_pkgs`, except wiring and what the contract tests measure. Report the ones that no type covers.
- Usually missing: errors and timeouts of the service. Provoke them; do not write tests that only run lines.
- Existing project below 90%: set `fail_under` to the current figure, raise it as tests are added and never lower it. New and changed code needs 90% from the start.
