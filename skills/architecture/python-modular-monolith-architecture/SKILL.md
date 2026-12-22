---
name: python-modular-monolith-architecture
description: Modular monolith architecture for Python - one deployable split into business modules with a public API each, private internals, owned database schemas, in-process events and boundaries enforced with import-linter. Use when an application has several business areas or teams, when splitting a tangled monolith or a Django project into modules, defining module boundaries or cross-module communication, or considering microservices without a need for independent deployment.
license: MIT
metadata:
  scope: architecture
  architecture: modular-monolith
  python: ">=3.12"
---

# Python Modular Monolith Architecture

One process and one deployment, divided into business modules that only know each other's public API.

## When Not to Use

Say so and propose a simpler structure before applying it to: a single business area, prototypes with an unknown domain, scripts, CLIs, libraries, or services that are already small. If parts truly need independent deployment or scaling, those parts are candidates for services. If the user still wants it, proceed.

## Structure

```
src/<package>/
├── modules/
│   └── <module>/
│       ├── api.py       # Public: API class, DTOs, errors
│       ├── events.py    # Public: events it publishes (only if any)
│       └── internal/    # Private: models, rules, queries, routes
├── shared/              # db.py, events.py: technical code only
└── main.py              # Composition root: wires modules and subscriptions
```

- Organize each `internal/` by the module's own complexity: plain functions for CRUD, an isolated domain for complex rules. Modules do not need the same internal style.
- `api.py` stays thin: when a method holds rules, move them to `internal/`.

## Rules

### Boundaries

- A module is a business capability (`billing`), never a technical layer or a table.
- Start with two or three modules; split later. Merging is a valid fix.
- Other modules import only `api.py` and `events.py`.
- Dependencies between modules are declared and acyclic.
- Finding, splitting and merging: [references/boundaries.md](references/boundaries.md).

### Public API

- Accepts and returns plain values and frozen dataclasses. Never ORM models, sessions or framework types.
- Methods express business operations and accept batches (`get_products(ids)`); no cross-module calls inside loops.
- Expose only what another module uses today.

### Data

- Only the owner module reads and writes its tables: no cross-module joins, `relationship` or raw SQL.
- One database schema per module (table prefix if the engine has no schemas).
- Cross-module foreign keys only to primary keys, declared by name.
- Copy values that must not change later (price at purchase) instead of reading them again.
- Details and cross-module screens: [references/data.md](references/data.md).

### Communication

- Need the answer to continue: call the module's API. Announcing that something happened: publish an event.
- Call other modules **before** opening your own session: nested sessions hold two connections and can exhaust the pool.
- One transaction per module. If two modules must commit together, question the boundary first.
- Publish events after commit. Handlers are idempotent.
- No internal HTTP and no message broker inside the monolith.
- Details: [references/communication.md](references/communication.md).

### Shared code

- `shared/` holds technical code used by all modules: base model, session, event bus. No business concepts, no `utils`.
- Two modules needing the same business concept: one owns it, or each has its own version.

## Enforcement

1. `uv add --dev import-linter`; merge [assets/importlinter.toml](assets/importlinter.toml) into `pyproject.toml`; run `uv run lint-imports` in CI.
2. Every module needs an entry in the `layers` list and its own `protected` contract.
3. Import rules do not see SQL or returned types: check both in review.
4. Never weaken a contract to make code pass; extend the API or move the code.

## Workflow

### New project

1. Agree on modules and their dependency direction with the user before creating folders.
2. Build one module end to end, then the second one that uses it.
3. Set up Enforcement together with the second module.

### Add a module

1. State its responsibility in one sentence and the data it owns.
2. Create `api.py` and `internal/`; add schema and migrations.
3. Add its import contracts.
4. Wire it in `main.py`.
5. Test it through its API: [references/testing.md](references/testing.md).

### Convert an existing application

One module at a time, least coupled first: move code without changing behavior, add `api.py`, redirect callers, add contracts, and only then separate data. Django: [references/django.md](references/django.md).

### Review

Report with `file:line`, in this order: access to another module's internals or tables; cycles; ORM models or sessions in public APIs; events published before commit or non-idempotent handlers; cross-module calls in loops; business code in `shared/`.

Turning a module into a service: [references/extraction.md](references/extraction.md).
