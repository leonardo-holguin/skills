---
name: python-vertical-slice-architecture
description: Vertical slice architecture for Python - code organized by use case, one module per feature with its request, response, rules and data access, minimal shared code and independence enforced with import-linter. Use when organizing an API or backend by feature, when changes touch many layer folders, when adding endpoints as self-contained features, or when deciding what to share or duplicate between features.
license: MIT
metadata:
  scope: architecture
  architecture: vertical-slice
  python: ">=3.12"
---

# Python Vertical Slice Architecture

Everything a use case needs lives together, so a change touches one place.

## When Not to Use

Say so and propose an alternative before applying it to:

- Few endpoints over the same tables with uniform CRUD: horizontal layers are shorter and consistent.
- Many invariants shared by most operations: a common domain model is needed, not independent slices.
- Several teams needing strict ownership of data: use modules with public APIs; slices can live inside them.
- Libraries, scripts and pipelines.

If the user still wants it, proceed.

## Structure

```
src/<package>/
├── features/
│   └── orders/
│       ├── place_order.py    # Request, response, handler, route
│       └── list_orders.py
├── db.py                     # Models and session, shared
└── main.py                   # Registers slices explicitly
```

- A slice is one use case named with a verb: `place_order`, not `orders`.
- One file per slice. Convert it to a package (`route.py`, `handler.py`, `queries.py`) above ~300 lines.
- Tests mirror slices: `tests/orders/test_place_order.py`, or `tests/unit/orders/...` if the project splits tests by type.

## Rules

### Slices

- A slice never imports another slice.
- Each has its own request and response models, even if they look like another's.
- Each uses the simplest design that works: a read can be one query in the endpoint; a complex command can have its own domain module.
- Commands separate `handle(session, command)` from the endpoint, so that other entry points can use it.
- The handler owns the transaction and commits once.
- One slice changes data or returns data for a screen; do not mix both purposes.

### Sharing

Default to duplicating. Extract only by this table:

| Repeated code | Action |
| --- | --- |
| Similar request/response models or queries | Keep duplicated |
| Business rule that must be the same everywhere | Move to a pure function or model method: `features/<area>/rules.py` or `domain/` |
| Technical code (session, auth, error mapping, pagination) | Shared module outside `features/` |
| Slice needs the effect of another slice | Extract the common operation without commit; or publish an event |

- Shared code never imports slices.
- No `BaseHandler`, generic CRUD or `utils`.
- No mediator or command bus: call the handler directly.

### Data

- Models are shared by all slices; rules that protect a row's consistency belong in the model or in the database, not repeated per slice.
- When an area's models are used only by that area, move them into it.

## Enforcement

`uv add --dev import-linter`, merge [assets/importlinter.toml](assets/importlinter.toml) into `pyproject.toml` and run `uv run lint-imports` in CI. Shared modules inside an area (`rules.py`) also match the independence contract: list the allowed imports in `ignore_imports`, or keep them in `domain/`.

## Workflow

### Add a feature

1. Copy no existing slice blindly: start from the request, the response and the rule.
2. Write the slice; follow [references/example.md](references/example.md).
3. Test it through its endpoint with a real database; unit-test only complex rules.
4. Register it in `main.py`.
5. Look for a business rule now present in three places; extract it.

### Convert from layers

One endpoint at a time, starting with those that change most: move its schema, service function and query into a slice, and delete what nobody else uses. Both styles can coexist during the change.

### Review

Report with `file:line`, in this order: the same business rule with different behavior in two slices; imports between slices; more than one commit per command; growing shared code; needless layers inside simple slices.

## Outgrowing it

| Signal | Next step |
| --- | --- |
| Areas with their own data and teams | Modules with a public API, slices inside |
| An area whose rules are shared by most of its slices | Isolated domain for that area |
