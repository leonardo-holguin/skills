# FastAPI + SQLAlchemy

Complete slice for one resource. Docstrings omitted for brevity.

## Models: `db/models.py`

```python
from enum import StrEnum

from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase): ...


class OrderStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(unique=True)
    status: Mapped[OrderStatus] = mapped_column(default=OrderStatus.DRAFT)
    lines: Mapped[list["OrderLine"]] = relationship(
        cascade="all, delete-orphan", lazy="raise"
    )


class OrderLine(Base):
    __tablename__ = "order_lines"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    sku: Mapped[str]
    quantity: Mapped[int]
```

## Queries: `db/queries/orders.py`

```python
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from shop.db.models import Order


def list_orders(session: Session, *, after_id: int = 0, limit: int) -> Sequence[Order]:
    query = (
        select(Order)
        .where(Order.id > after_id)
        .order_by(Order.id)
        .limit(limit)
        .options(selectinload(Order.lines))
    )
    return session.scalars(query).all()


def get_order_for_update(session: Session, order_id: int) -> Order | None:
    query = (
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.lines))
        .with_for_update()  # Ignored by SQLite
    )
    return session.scalars(query).one_or_none()
```

## Service: `services/orders.py`

```python
from collections.abc import Mapping

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from shop.db.models import Order, OrderLine, OrderStatus
from shop.db.queries.orders import get_order_for_update
from shop.services.errors import (
    DuplicateReferenceError,
    OrderNotConfirmableError,
    OrderNotFoundError,
)


def create_order(
    session: Session, *, reference: str, quantities: Mapping[str, int]
) -> Order:
    lines = [OrderLine(sku=sku, quantity=qty) for sku, qty in quantities.items()]
    order = Order(reference=reference, lines=lines)
    session.add(order)
    try:
        session.flush()  # The unique constraint decides, not a previous SELECT
    except IntegrityError as exc:
        session.rollback()
        raise DuplicateReferenceError(reference) from exc
    session.commit()
    return order


def confirm_order(session: Session, order_id: int) -> Order:
    order = get_order_for_update(session, order_id)
    if order is None:
        raise OrderNotFoundError(order_id)
    if order.status is not OrderStatus.DRAFT or not order.lines:
        raise OrderNotConfirmableError(order_id)
    order.status = OrderStatus.CONFIRMED
    session.commit()
    return order
```

`IntegrityError` covers every constraint of the flush. With several constraints, check the constraint name before translating.

## Session: `api/deps.py`

```python
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session  # Closing rolls back anything the service did not commit


type SessionDep = Annotated[Session, Depends(get_session)]
```

## Errors: `api/errors.py`

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from shop.services.errors import OrderNotFoundError, ShopError

STATUS_BY_ERROR: dict[type[ShopError], int] = {OrderNotFoundError: 404}


def handle_shop_error(_: Request, exc: Exception) -> JSONResponse:
    status = next((s for t, s in STATUS_BY_ERROR.items() if isinstance(exc, t)), 409)
    return JSONResponse({"code": type(exc).__name__}, status_code=status)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ShopError, handle_shop_error)
```

## Schemas: `api/schemas.py`

```python
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class OrderCreate(BaseModel):
    reference: Annotated[str, Field(min_length=1, max_length=50)]
    quantities: dict[str, Annotated[int, Field(gt=0)]]


class OrderLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sku: str
    quantity: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reference: str
    status: str
    lines: list[OrderLineOut]
```

## Routes: `api/routes/orders.py`

```python
from typing import Annotated

from fastapi import APIRouter, Query

from shop.api.deps import SessionDep
from shop.api.schemas import OrderCreate, OrderOut
from shop.db.queries import orders as order_queries
from shop.services import orders as order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", status_code=201)
def create_order(body: OrderCreate, session: SessionDep) -> OrderOut:
    order = order_service.create_order(
        session, reference=body.reference, quantities=body.quantities
    )
    return OrderOut.model_validate(order)


@router.post("/{order_id}/confirm")
def confirm_order(order_id: int, session: SessionDep) -> OrderOut:
    return OrderOut.model_validate(order_service.confirm_order(session, order_id))


@router.get("")
def list_orders(
    session: SessionDep,
    after_id: int = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[OrderOut]:
    orders = order_queries.list_orders(session, after_id=after_id, limit=limit)
    return [OrderOut.model_validate(order) for order in orders]
```

Sync `Session` needs `def` routes (run in a thread pool); `async def` with sync I/O blocks the event loop.

## App: `main.py`

```python
from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from shop.api.errors import register_error_handlers
from shop.api.routes import orders


def create_app(database_url: str) -> FastAPI:
    app = FastAPI()
    app.state.session_factory = sessionmaker(
        create_engine(database_url), expire_on_commit=False
    )
    register_error_handlers(app)
    app.include_router(orders.router)
    return app
```

- `expire_on_commit=False` avoids a reload of every object after commit when building the response.
- Schema changes go through Alembic; never `create_all` in production.

## Async variant

- `create_async_engine`, `async_sessionmaker(expire_on_commit=False)`, `AsyncSession`; services, queries and routes become `async`.
- Implicit lazy loading raises `MissingGreenlet`; `lazy="raise"` surfaces the same mistake earlier.
- One `AsyncSession` per task: never share it across `asyncio.gather` or a `TaskGroup`.
