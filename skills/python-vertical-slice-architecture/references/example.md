# Example: FastAPI + SQLAlchemy

Docstrings omitted for brevity.

## Command slice: `features/orders/place_order.py`

```python
from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from shop.db import Order, SessionDep

router = APIRouter()


class PlaceOrder(BaseModel):
    sku: str = Field(min_length=1)
    quantity: int = Field(gt=0)


class OrderPlaced(BaseModel):
    id: int


def handle(session: Session, command: PlaceOrder) -> OrderPlaced:
    order = Order(sku=command.sku, quantity=command.quantity)
    session.add(order)
    session.commit()
    return OrderPlaced(id=order.id)


@router.post("/orders", status_code=201)
def endpoint(command: PlaceOrder, session: SessionDep) -> OrderPlaced:
    return handle(session, command)
```

## Read slice: `features/orders/list_orders.py`

```python
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import select

from shop.db import Order, SessionDep

router = APIRouter()


class OrderItem(BaseModel):
    id: int
    sku: str


@router.get("/orders")
def endpoint(
    session: SessionDep, limit: Annotated[int, Query(ge=1, le=100)] = 50
) -> list[OrderItem]:
    # Read slice without rules: the query is the whole feature
    query = select(Order.id, Order.sku).where(~Order.cancelled).order_by(Order.id)
    rows = session.execute(query.limit(limit))
    return [OrderItem(id=row.id, sku=row.sku) for row in rows]
```

## Registration: `main.py`

```python
from shop.features.orders import list_orders, place_order

SLICES = (list_orders, place_order)


def create_app(engine: Engine) -> FastAPI:
    app = FastAPI()
    app.state.session_factory = sessionmaker(engine)
    for slice_module in SLICES:
        app.include_router(slice_module.router)
    return app
```

Explicit registration keeps the list of features visible and avoids import side effects.

## Tests

```python
def test_placed_order_is_listed(client: TestClient) -> None:
    placed = client.post("/orders", json={"sku": "pen", "quantity": 1})

    assert placed.status_code == 201
    assert client.get("/orders").json() == [{"id": placed.json()["id"], "sku": "pen"}]


def test_quantity_must_be_positive(client: TestClient) -> None:
    response = client.post("/orders", json={"sku": "pen", "quantity": 0})
    assert response.status_code == 422
```

- Prepare state through other endpoints or by inserting rows; do not call other slices' handlers in assertions.
- Never commit in a FastAPI `yield` dependency: its exit code can run after the response is sent.

## Areas with rules

```
features/orders/
├── cancel_order.py
├── place_order.py
└── rules.py          # Pure functions used by several slices of the area
```

`rules.py` has no session, framework or slice imports.
