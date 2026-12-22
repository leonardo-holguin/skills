# Testing

| Target | Test with |
| --- | --- |
| Module behavior | Its public API and a real database. Most tests live here |
| Complex internal rules | Unit tests inside the module |
| Communication between modules | A few tests with modules wired by `main.py` |
| Boundaries | `lint-imports` in CI |

- Use the real dependencies of a module: same process and database, so stubs save little. Stub only modules that reach external systems.
- Prepare data through the owners' APIs, not by inserting into their tables.
- Tests never import another module's `internal/`.
- Test each handler twice with the same event.

```python
def test_placing_an_order_publishes_it(modules: Modules, bus: EventBus) -> None:
    published: list[OrderPlaced] = []
    bus.subscribe(OrderPlaced, published.append)
    product_id = modules.catalog.add_product(name="Pen", price_cents=150)

    order_id = modules.orders.place_order(product_id=product_id, quantity=2)

    assert published == [OrderPlaced(order_id, total_cents=300)]


def test_order_is_invoiced_once(modules: Modules, bus: EventBus) -> None:
    product_id = modules.catalog.add_product(name="Pen", price_cents=150)
    order_id = modules.orders.place_order(product_id=product_id, quantity=2)

    bus.publish(OrderPlaced(order_id, total_cents=300))  # Redelivery

    assert modules.billing.invoiced_total(order_id) == 300
```

Place tests per module (`tests/orders/`, `tests/billing/`; inside each type if the project splits them: `tests/unit/orders/`) so that a change runs only the affected ones first.
