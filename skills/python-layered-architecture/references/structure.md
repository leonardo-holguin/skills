# Structure

## Where code goes

| Code | Location |
| --- | --- |
| Input format, ranges, required fields | `api/schemas.py` |
| Rule that depends on stored state | `services/<resource>.py` |
| Pure calculation shared by services | Function in `services/`, without `session` |
| Uniqueness, foreign keys, non-null | Constraint in `db/models.py` |
| Filtering, joins, aggregates | `db/queries/<resource>.py` |
| Authentication, current user | `api/deps.py`; pass the user id to the service |
| Permission that depends on stored state | Service |
| HTTP call to another system | `clients/<system>.py`, returning typed objects |
| Session factory, settings | Created in `main.py` |

## By feature

```
src/shop/
├── orders/       # routes.py schemas.py service.py queries.py models.py errors.py
├── customers/
├── shared/       # Base, session dependency, error handler
└── main.py
```

- Same layers and rules inside each feature. Contract: `containers = ["shop.orders", "shop.customers"]` with `layers = ["routes", "service", "queries", "models"]`.
- A feature uses another through its `service` or `queries`, never its `routes`.
- Import every `models` module before creating metadata or running Alembic; relationships across features use string names.
- Migrate one feature at a time, in changes that only move code.
