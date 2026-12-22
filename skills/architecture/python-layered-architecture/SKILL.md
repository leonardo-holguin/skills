---
name: python-layered-architecture
description: Layered (n-tier) architecture for Python - presentation, service and data layers, service-owned transactions, direct SQLAlchemy Session use, named queries, enforced import rules and tests against a real database. Use when creating, extending or reviewing CRUD APIs, small web backends or internal tools with routers, services and models, deciding where code or commits belong, or simplifying needless repositories and pass-through services.
license: MIT
metadata:
  scope: architecture
  architecture: layered
  python: ">=3.12"
---

# Python Layered Architecture

Three layers with imports pointing downward, coupled to the ORM on purpose, with no abstraction that does not earn its place.

## When Not to Use

Say so and propose an alternative before applying it to:

- Complex domains: many states, rules that interact, logic needing exhaustive tests without a database. Isolate the domain instead.
- Scripts and one-file tools: no layers needed.
- Django: follow its own app structure.

If the user still wants it, proceed.

## Structure

```
src/<package>/
├── api/          # routes/, schemas.py, errors.py, deps.py
├── services/     # One module per resource, errors.py
├── db/           # models.py, queries/
├── clients/      # External APIs, only if any
├── config.py     # Only if there are settings
└── main.py       # Builds the app
```

- Imports: `main → api → services → db | clients → config`. Skipping a layer downward is allowed; importing upward is not.
- A CLI or worker is another presentation package next to `api/`, using the same services.
- More than ~8 resources, or most changes touch every folder: organize by feature. See [references/structure.md](references/structure.md).

## Rules

### Presentation

- A route validates input, calls one service or named query, and shapes the response. No business rules, no queries, no `commit`.
- Separate input and output schemas. Never return an ORM model without an explicit output schema.
- Map service errors to status codes in one central handler.

### Services

- Hold business rules and the transaction.
- Module-level functions taking `session` first and business values as keyword arguments; not request schemas. Use a class only to inject collaborators such as API clients.
- Use `Session` directly (`get`, `add`, `delete`, `flush`).
- Raise service errors, never `HTTPException`.
- Named by action: `confirm_order`, not `update_order_status`.
- Split a module by action group when it exceeds ~300 lines.

### Data

- Models hold columns, constraints, relationships and trivial derived properties.
- Extract a named query to `db/queries/` when it is reused or goes beyond a lookup by key. Queries never commit.
- Load relationships explicitly (`selectinload`, `joinedload`) and set `lazy="raise"` to expose N+1 problems.
- Enforce uniqueness and references with database constraints; translate `IntegrityError` in the service. A previous `SELECT` does not prevent races.
- Every list query has a limit and a stable order.

### Transactions

- The public service function commits once, at the end. Queries, helpers and routes never commit.
- Never commit in a FastAPI `yield` dependency: its exit code can run after the response is sent, so a failed commit still returns success.
- Services do not call other committing services. Move the shared step to a helper that does not commit and call it from both.
- Lock (`with_for_update`) or version rows that are read, checked and then updated.
- No external API calls between the first write and the commit.

## Avoid

| Smell | Fix |
| --- | --- |
| Service that only forwards to a query | Call the named query from the route |
| Generic `BaseRepository[T]` or repository per table | Use `Session`; keep named queries |
| `Protocol`/ABC over services or the database | Remove; one implementation, tested for real |
| DTOs copied between service and data | Return the ORM model; map once, in the route |
| Mocked `Session` in tests | Real database with rollback per test |

## Enforcement

`uv add --dev import-linter`, merge [assets/importlinter.toml](assets/importlinter.toml) into `pyproject.toml` and run `uv run lint-imports` in CI. Never weaken a contract to make code pass; move the code.

## Workflow

### New project

1. Create only the modules the first resource needs.
2. FastAPI or SQLAlchemy: follow [references/fastapi-sqlalchemy.md](references/fastapi-sqlalchemy.md).
3. Set up Enforcement and the test fixtures in [references/testing.md](references/testing.md).

### Add a feature

1. Model and migration.
2. Service function with its errors; tests against the database.
3. Named query if needed.
4. Schemas, route and error mapping; one API test per route.
5. Run linter, type checker, `lint-imports` and tests.

### Review

Report with `file:line`, in this order: missing or misplaced commits; races on read-check-write; upward imports; rules or queries in routes; N+1 and unbounded lists; needless abstractions.

Signs that the project is outgrowing this architecture: [references/evolution.md](references/evolution.md).
