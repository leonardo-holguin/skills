# Structure

## Where code goes

| Code | Location |
| --- | --- |
| Rule that is true without a computer (limits, states, totals) | `domain/` |
| Rule spanning several entities | Function in `domain/` receiving them |
| Order of steps, transaction, notification | `application/<use_case>.py` |
| Interface to a database, API, clock or queue | `application/ports.py` |
| Read DTOs | Next to their query port |
| Request/response schemas, status codes | `adapters/inbound/` |
| ORM models, migrations, SDK clients | `adapters/outbound/` |
| Settings and environment variables | Read in `bootstrap.py`, passed as values |
| Authentication | Inbound adapter; passes an actor id inward |
| Permission that depends on business state | `domain/` |

## Naming

| Element | Pattern | Example |
| --- | --- | --- |
| Use case | Verb + noun | `ConfirmOrder` in `confirm_order.py` |
| Port | Role, no `I` prefix or `Port` suffix | `OrderRepository`, `OrderNotifier` |
| Adapter | Technology + role | `SqlOrderRepository`, `SmtpOrderNotifier` |
| Fake | `InMemory` / `Recording` + role | `InMemoryOrderRepository` |

## Growth

- `ports.py` over ~200 lines: split into a `ports/` package by capability.
- Several business areas: one hexagon per area, sharing only the process and the bootstrap.

```
src/shop/
├── orders/      # domain/ application/ adapters/
├── billing/     # domain/ application/ adapters/
└── bootstrap.py
```

- An area calls another through a port implemented by an adapter that uses the other area's use cases, never its domain or tables.
- With this layout, set `containers = ["shop.orders", "shop.billing"]` and relative layer names in the `layers` contract, and point `ROOT` in `test_architecture.py` to each area.
