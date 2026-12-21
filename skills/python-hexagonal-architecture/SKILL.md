---
name: python-hexagonal-architecture
description: Hexagonal architecture (ports and adapters, also Clean or Onion Architecture) for Python - pure domain, use cases, Protocol ports, adapters, composition root, unit of work, enforced import rules and tests per layer. Use when creating, extending, reviewing or migrating a project with hexagonal, clean or onion architecture, isolating business logic from frameworks or databases, or working with ports, adapters, use cases or repositories.
license: MIT
metadata:
  scope: architecture
  architecture: hexagonal
  python: ">=3.12"
---

# Python Hexagonal Architecture

Keep business rules independent of frameworks and I/O, with as few abstractions as possible.

## When Not to Use

Say so and propose a simpler structure before applying it to: CRUD without business rules, scripts, prototypes, thin wrappers over one API, or Django projects built around its ORM and admin. If the user still wants it, proceed.

## Structure

```
src/<package>/
├── domain/          # Entities, value objects, domain errors
├── application/     # Use cases, ports.py
├── adapters/
│   ├── inbound/     # http, cli, worker: call use cases
│   └── outbound/    # sql, payment API, email: implement ports
└── bootstrap.py     # Composition root
```

- Dependencies point inward: `bootstrap → adapters → application → domain`.
- Start each adapter as one module; split into a package when it grows.
- Existing project with equivalent names (`infrastructure`, `driven`): keep them.

Naming, growth and several business areas: [references/structure.md](references/structure.md).

## Rules

### Domain

- Standard library only; synchronous; no I/O, logging or environment access.
- Entities are `@dataclass(slots=True)` that protect their invariants with methods (`order.confirm()`); value objects add `frozen=True`.
- Current time, random values and generated ids arrive as arguments.
- Raises domain errors; knows nothing about HTTP, SQL or serialization.

### Application

- One class per use case: dependencies in `__init__`, one public `execute` method. Instances are shared across requests, so they hold no request state.
- Orchestrates: load, call the entity, save, commit, notify. A business `if` here belongs in the domain.
- Owns the transaction boundary. Details: [references/transactions.md](references/transactions.md).
- Never returns framework or ORM objects.

### Ports

- `Protocol` classes in `application/ports.py`, defined by what the use case needs, in business terms: `get(order_id) -> Order | None`.
- No infrastructure types in signatures (`Session`, `Response`, `dict` rows).
- Only for real I/O or non-determinism. No ports for use cases, domain logic or inbound adapters.
- One repository per aggregate, not per table. No generic `Repository[T]`.

### Adapters

- Outbound: implement a port structurally (no inheritance), map data, translate library exceptions into domain or application errors.
- Inbound: validate input, call one use case, map result and errors. No business rules.
- Pydantic, ORM models and SDK types never leave this layer.
- Adapters do not import each other.

### Reads

- Lists, searches and reports skip entities: a query port returns frozen DTOs built directly from SQL.
- Inbound adapters may call a query port without a use case when there is no rule to apply.

### Composition

- Only `bootstrap.py` instantiates adapters and wires use cases. No DI container unless the project has one.
- Framework DI (`Depends`) delivers wired use cases or request data (current user); it never builds adapters.

### Async

- Choose sync or async per application: async I/O makes ports and use cases `async`; the domain stays sync.

## Avoid Over-engineering

- Do not add a mapping layer between identical shapes *inside* the core; map only at adapters.
- No interface with a single implementation unless it is a port.
- No `services/`, `managers/`, `utils/` or empty folders "for later".
- No event bus, CQRS or event sourcing by default. See [references/ddd-cqrs.md](references/ddd-cqrs.md) only if the user asks or the domain clearly needs them.

## Enforcement

1. `uv add --dev import-linter`; merge [assets/importlinter.toml](assets/importlinter.toml) into `pyproject.toml`.
2. Copy [assets/test_architecture.py](assets/test_architecture.py) to `tests/`, or to `tests/architecture/` if tests are split by type (then use `parents[2]` in `ROOT`): it fails when the core imports third-party or I/O modules.
3. Run both in CI. Never weaken a contract to make code pass; move the code.

## Workflow

### New project

1. Create only what the first use case needs.
2. Set up Enforcement before adding the second use case.
3. FastAPI or SQLAlchemy: follow [references/fastapi-sqlalchemy.md](references/fastapi-sqlalchemy.md).

### Add a feature

1. Domain: rule and unit tests.
2. Use case: with in-memory fakes; add port methods only as needed.
3. Outbound adapter: implement the port; run the shared contract tests.
4. Inbound adapter: route, command or consumer.
5. Wire in `bootstrap.py`; one end-to-end test.
6. Run linter, type checker, `lint-imports` and tests.

Testing per layer: [references/testing.md](references/testing.md).

### Migrate existing code

One use case at a time, with characterization tests first: extract the rule to `domain/`, wrap existing I/O behind a port, move the entry point last. Do not migrate CRUD areas without rules.

### Review

Report with `file:line`, in this order: inward-rule violations; business rules in adapters or use cases; infrastructure types in ports; wrong transaction boundary; needless ports or mappings.
