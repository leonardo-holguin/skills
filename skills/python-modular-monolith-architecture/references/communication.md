# Communication

Docstrings omitted for brevity.

## Public API and direct call

```python
@dataclass(frozen=True, slots=True)
class ProductInfo:
    id: int
    name: str
    price_cents: int


class CatalogApi:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def add_product(self, *, name: str, price_cents: int) -> int:
        with self._session_factory() as session:
            product = Product(name=name, price_cents=price_cents)
            session.add(product)
            session.commit()
            return product.id

    def get_products(self, ids: Collection[int]) -> dict[int, ProductInfo]:
        query = select(Product).where(Product.id.in_(ids))
        with self._session_factory() as session:
            return {
                p.id: ProductInfo(p.id, p.name, p.price_cents)
                for p in session.scalars(query)
            }
```

```python
class UnknownProductError(Exception): ...


class OrdersApi:
    def __init__(
        self, session_factory: SessionFactory, catalog: CatalogApi, bus: EventBus
    ) -> None:
        self._session_factory = session_factory
        self._catalog = catalog
        self._bus = bus

    def place_order(self, *, product_id: int, quantity: int) -> int:
        # Call other modules before opening this module's session
        product = self._catalog.get_products([product_id]).get(product_id)
        if product is None:
            raise UnknownProductError(product_id)
        total_cents = product.price_cents * quantity

        with self._session_factory() as session:
            order = Order(
                product_id=product_id, quantity=quantity, total_cents=total_cents
            )
            session.add(order)
            session.commit()
            order_id = order.id

        self._bus.publish(OrderPlaced(order_id, total_cents))
        return order_id
```

- Real operations with more rules delegate to `internal/`.
- The constructor makes dependencies on other modules visible.

## Events

```python
@dataclass(frozen=True, slots=True)
class OrderPlaced:
    order_id: int
    total_cents: int
```

- Past tense, immutable, with ids and the values consumers need; no ORM objects.
- The publisher does not know its consumers; the consumer imports the publisher's `events.py`.

```python
class EventBus:
    def __init__(self) -> None:
        self._handlers: defaultdict[type, list[Callable[[Any], None]]] = defaultdict(
            list
        )

    def subscribe[E](self, event_type: type[E], handler: Callable[[E], None]) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: object) -> None:
        for handler in self._handlers[type(event)]:
            try:
                handler(event)
            except Exception:  # The publisher already committed: isolate each handler
                logger.exception("Event handler failed", extra={"event": repr(event)})
```

```python
class BillingApi:
    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def on_order_placed(self, event: OrderPlaced) -> None:
        query = select(Invoice.id).where(Invoice.order_id == event.order_id)
        with self._session_factory() as session:
            if session.scalar(query) is not None:
                return  # Already handled; the unique constraint covers races
            session.add(Invoice(order_id=event.order_id, total_cents=event.total_cents))
            session.commit()
```

Limits of the in-process bus:

- Handlers run synchronously in the publisher's request: keep them short or enqueue a job.
- A crash after commit, or a failing handler, loses the event. Acceptable only if the effect can be missed or repaired.

## Outbox

Use when losing the event is unacceptable:

1. Insert the event into an outbox table of the publishing module, in the same transaction as the change.
2. A worker reads pending rows (`FOR UPDATE SKIP LOCKED`), calls handlers and marks them as done.
3. Delivery is at least once: handlers must be idempotent.

Add it for the specific events that need it, not for all.

## Composition root

```python
@dataclass(frozen=True, slots=True)
class Modules:
    catalog: CatalogApi
    orders: OrdersApi
    billing: BillingApi


def build_modules(session_factory: SessionFactory, bus: EventBus) -> Modules:
    catalog = CatalogApi(session_factory)
    orders = OrdersApi(session_factory, catalog, bus)
    billing = BillingApi(session_factory)
    bus.subscribe(OrderPlaced, billing.on_order_placed)
    return Modules(catalog, orders, billing)
```

Routes live in each module's `internal/`, receive the module's API object, and are mounted here.
