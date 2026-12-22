# Design Principles

Minimal examples. Docstrings omitted for brevity; real code must include them.

## SRP: Single Responsibility

```python
# Bad: parsing, validation and persistence in one place
def import_users(path: Path, db: Database) -> None: ...

# Good: each unit has one reason to change
def read_rows(path: Path) -> list[dict[str, str]]: ...
def parse_user(row: Mapping[str, str]) -> User: ...
def save_users(users: Iterable[User], repo: UserRepository) -> None: ...
```

## OCP: Open/Closed

```python
# Bad: every new format edits this function
def export(report: Report, fmt: str) -> bytes:
    if fmt == "csv": ...
    elif fmt == "json": ...

# Good: new formats register without modifying existing code
EXPORTERS: Final[dict[str, Callable[[Report], bytes]]] = {
    "csv": export_csv,
    "json": export_json,
}

def export(report: Report, fmt: str) -> bytes:
    return EXPORTERS[fmt](report)
```

## LSP: Liskov Substitution

```python
# Bad: subclass breaks the parent contract
class ReadOnlyStore(Store):
    def save(self, item: Item) -> None:
        raise NotImplementedError

# Good: separate abstractions for separate capabilities
class Reader(Protocol):
    def get(self, key: str) -> Item: ...

class Writer(Protocol):
    def save(self, item: Item) -> None: ...
```

## ISP: Interface Segregation

Depend on the smallest `Protocol` the consumer needs.

```python
class SupportsSend(Protocol):
    def send(self, to: str, body: str) -> None: ...

def notify(sender: SupportsSend, user: User) -> None:
    sender.send(user.email, "Welcome")
```

## DIP: Dependency Inversion

```python
# Bad: hard dependency, untestable
class OrderService:
    def __init__(self) -> None:
        self._repo = PostgresOrderRepository()

# Good: concrete collaborator injected; enough with a single implementation
class OrderService:
    def __init__(self, session: Session) -> None:
        self._session = session

# Good: replaceable external service behind a Protocol
class PaymentGateway(Protocol):
    def charge(self, order: Order) -> Receipt: ...

class Checkout:
    def __init__(self, gateway: PaymentGateway) -> None:
        self._gateway = gateway
```

## DRY

- Duplicate knowledge (business rules, constants, formats) must live in one place.
- Similar-looking code with different reasons to change is not duplication; do not merge it.
- Wait for the third occurrence before abstracting.

## KISS / YAGNI

- Plain functions before classes; classes only when state and behavior belong together.
- No abstract base class with a single implementation unless it is a boundary (I/O, external service).
- No configuration options, hooks or plugin systems without a current need.

## Composition over Inheritance

```python
# Bad
class LoggingCache(Cache, Logger): ...

# Good
class CachedClient:
    def __init__(self, client: Client, cache: Cache) -> None:
        self._client = client
        self._cache = cache
```

## Separation of I/O and Logic

```python
# Good: pure core, thin I/O shell
def apply_discount(total: Decimal, rate: Decimal) -> Decimal:
    return total * (1 - rate)

def checkout(cart_id: str, repo: CartRepository) -> Decimal:
    cart = repo.get(cart_id)
    return apply_discount(cart.total, cart.discount_rate)
```

## Law of Demeter

```python
# Bad
city = order.customer.address.city

# Good: ask the closest collaborator
city = order.shipping_city()
```
