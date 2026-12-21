# DDD and CQRS (Optional)

Add each piece only when its condition is met.

| Piece | Add when | Rule |
| --- | --- | --- |
| Aggregate | Several entities must be consistent together | Load and save through the root; reference other aggregates by id |
| Domain service | A rule needs several aggregates | Pure function in `domain/`, not a class |
| Domain events | Several independent reactions to one change | Entity records them; use case dispatches after commit |
| Outbox | Losing an event is unacceptable | Same transaction as the change; consumers are idempotent |
| Bounded contexts | The same word means different things per area | One hexagon each; translate at the border |
| CQRS (separate read model) | Reads and writes differ strongly in shape or load | Start with query ports on the same database |
| Event sourcing | The history itself is a business requirement | Only on explicit request |

- Query ports already give the useful part of CQRS; a separate read store adds eventual consistency.
- Command and query buses add indirection without benefit in most Python projects; call the use case directly.
