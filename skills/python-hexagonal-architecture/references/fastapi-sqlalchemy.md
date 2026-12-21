# FastAPI + SQLAlchemy

Complete slice for one use case. Docstrings omitted for brevity.

## Domain

```python
from dataclasses import dataclass, field
from enum import StrEnum


class ShopError(Exception): ...


class OrderNotFoundError(ShopError): ...


class EmptyOrderError(ShopError): ...


class OrderAlreadyConfirmedError(ShopError): ...


class OrderStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError(self.quantity)


@dataclass(slots=True)
class Order:
    id: str
    lines: list[OrderLine] = field(default_factory=list)
    status: OrderStatus = OrderStatus.DRAFT

    @property
    def total_cents(self) -> int:
        return sum(line.quantity * line.unit_price_cents for line in self.lines)

    def confirm(self) -> None:
        if self.status is OrderStatus.CONFIRMED:
            raise OrderAlreadyConfirmedError(self.id)
        if not self.lines:
            raise EmptyOrderError(self.id)
        self.status = OrderStatus.CONFIRMED
```

## Outbound adapter

```python
class Base(DeclarativeBase): ...


class OrderRow(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(primary_key=True)
    status: Mapped[str]
    lines: Mapped[list["OrderLineRow"]] = relationship(
        cascade="all, delete-orphan", order_by="OrderLineRow.position"
    )


class OrderLineRow(Base):
    __tablename__ = "order_lines"
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str]
    quantity: Mapped[int]
    unit_price_cents: Mapped[int]


def to_domain(row: OrderRow) -> Order:
    lines = [OrderLine(r.sku, r.quantity, r.unit_price_cents) for r in row.lines]
    return Order(row.id, lines, OrderStatus(row.status))


def to_row(order: Order) -> OrderRow:
    lines = [
        OrderLineRow(
            order_id=order.id,
            position=position,
            sku=line.sku,
            quantity=line.quantity,
            unit_price_cents=line.unit_price_cents,
        )
        for position, line in enumerate(order.lines)
    ]
    return OrderRow(id=order.id, status=order.status.value, lines=lines)


class SqlOrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, order_id: str) -> Order | None:
        # Locks the row until commit; ignored by SQLite
        row = self._session.get(OrderRow, order_id, with_for_update=True)
        return None if row is None else to_domain(row)

    def save(self, order: Order) -> None:
        self._session.merge(to_row(order))


class SqlUnitOfWork:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session = session_factory()
        self.orders = SqlOrderRepository(self._session)

    def commit(self) -> None:
        self._session.commit()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._session.close()  # Rolls back anything not committed


class SqlOrderQueries:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_orders(self, *, limit: int) -> Sequence[OrderSummary]:
        total = func.sum(OrderLineRow.quantity * OrderLineRow.unit_price_cents)
        query = (
            select(OrderRow.id, OrderRow.status, func.coalesce(total, 0))
            .outerjoin(OrderRow.lines)
            .group_by(OrderRow.id, OrderRow.status)
            .order_by(OrderRow.id)
            .limit(limit)
        )
        with self._session_factory() as session:
            return [OrderSummary(*row) for row in session.execute(query)]
```

- ORM models are separate from entities: SQLAlchemy instrumentation and lazy loading must not reach the domain.
- `merge` needs complete primary keys, including child rows; otherwise it inserts duplicates.
- Map everything inside the session; lazy loading fails after it closes.
- Alembic lives with this adapter; its `env.py` imports `Base.metadata`.

## Inbound adapter

```python
STATUS_BY_ERROR: dict[type[ShopError], int] = {OrderNotFoundError: 404}


class ConfirmedResponse(BaseModel):
    order_id: str
    total_cents: int


class OrderSummaryResponse(BaseModel):
    id: str
    status: str
    total_cents: int


def create_app(*, confirm_order: ConfirmOrder, order_queries: OrderQueries) -> FastAPI:
    app = FastAPI()

    @app.exception_handler(ShopError)
    def handle_shop_error(_: Request, exc: ShopError) -> JSONResponse:
        status = STATUS_BY_ERROR.get(type(exc), 409)
        return JSONResponse({"code": type(exc).__name__}, status_code=status)

    @app.post("/orders/{order_id}/confirm")
    def confirm(order_id: str) -> ConfirmedResponse:
        total = confirm_order.execute(order_id)
        return ConfirmedResponse(order_id=order_id, total_cents=total)

    @app.get("/orders")
    def list_orders(
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ) -> list[OrderSummaryResponse]:
        return [
            OrderSummaryResponse(id=o.id, status=o.status, total_cents=o.total_cents)
            for o in order_queries.list_orders(limit=limit)
        ]

    return app
```

- Use cases arrive as arguments; endpoints are closures. Split into `create_<area>_router(...)` functions as it grows.
- Sync use cases need `def` endpoints (run in a thread pool); `async def` with sync I/O blocks the event loop.
- Response schemas are explicit, so domain changes do not alter the public API.

## Bootstrap

```python
def build_app(database_url: str) -> FastAPI:
    session_factory = sessionmaker(create_engine(database_url))
    return create_app(
        confirm_order=ConfirmOrder(
            uow_factory=lambda: SqlUnitOfWork(session_factory),
            notifier=LogOrderNotifier(),
        ),
        order_queries=SqlOrderQueries(session_factory),
    )
```

Run with an application factory that reads settings: `uvicorn --factory <package>.main:create`.

## Async variant

- `create_async_engine`, `async_sessionmaker`, `AsyncSession`; ports, unit of work (`__aenter__`/`__aexit__`) and `execute` become `async`.
- Load relationships eagerly (`selectinload`): implicit lazy loading raises `MissingGreenlet`.
