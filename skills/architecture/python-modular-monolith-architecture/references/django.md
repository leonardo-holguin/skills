# Django

One Django app per module, with the same rules.

| Concept | In Django |
| --- | --- |
| Module | App package; `models.py`, `admin.py` and `migrations/` stay where Django expects them |
| Public API | `api.py` with functions returning dataclasses |
| Private internals | Everything except `api.py` and `events.py` |
| Schema per module | Default app-label table prefix |
| Cross-module foreign key | `ForeignKey("catalog.Product", on_delete=PROTECT, related_name="+")` |
| Publish after commit | `transaction.on_commit(lambda: bus.publish(event), robust=True)` |
| Wiring | `AppConfig.ready()` |

- `related_name="+"` removes the reverse accessor; use `order.product_id`, not `order.product.name`.
- No model signals between modules: they are implicit and run inside the transaction. Publish explicit events.
- Without an `internal/` package, list private modules (`models`, `services`, `views`...) in each `protected` contract.
- Keep the framework's strengths inside each module: ORM, admin and forms need no extra layers.
- Existing apps split by table or page: regroup them by capability before adding rules. Moving models between apps requires `SeparateDatabaseAndState` migrations.
