# Pythonic Idioms

Bad/good pairs for rules that are often misapplied. Docstrings omitted for brevity.

## Guard clauses

```python
# Bad
def process(order: Order | None) -> None:
    if order is not None:
        if order.is_paid:
            ship(order)

# Good
def process(order: Order | None) -> None:
    if order is None or not order.is_paid:
        return
    ship(order)
```

## Mutable defaults

```python
# Bad
def add(item: str, items: list[str] = []) -> list[str]: ...

# Good
def add(item: str, items: list[str] | None = None) -> list[str]:
    items = [] if items is None else items
    ...
```

## Keyword-only flags

```python
# Bad: send(msg, True, False)
def send(msg: str, urgent: bool, retry: bool) -> None: ...

# Good: send(msg, urgent=True)
def send(msg: str, *, urgent: bool = False, retry: bool = True) -> None: ...
```

## Data containers

```python
# Bad
user = {"id": 1, "name": "Ana"}

# Good
@dataclass(slots=True, frozen=True)
class User:
    id: int
    name: str
```

## Constants and enums

```python
# Bad
if status == 3: ...

# Good
class Status(StrEnum):
    PENDING = "pending"
    SHIPPED = "shipped"

if status is Status.SHIPPED: ...
```

## Iteration

```python
# Bad
for i in range(len(names)):
    print(i, names[i], ages[i])

# Good
for i, (name, age) in enumerate(zip(names, ages, strict=True)):
    ...
```

## Comprehensions and generators

```python
# Good: comprehension for building collections
active = [u for u in users if u.is_active]

# Good: generator for streaming or single-pass aggregation
total = sum(item.price for item in cart)

# Bad: comprehension for side effects or deeply nested logic
[send(u) for u in users]
```

## EAFP

```python
# Bad: race condition between check and use
if path.exists():
    data = path.read_text()

# Good
try:
    data = path.read_text()
except FileNotFoundError:
    data = ""
```

## Resources

```python
# Bad
f = open(path)
data = f.read()
f.close()

# Good
data = path.read_text(encoding="utf-8")

with path.open(encoding="utf-8") as f:
    for line in f: ...
```

## Paths

```python
# Bad
os.path.join(base, "data", "file.csv")

# Good
base / "data" / "file.csv"
```

## Pattern matching

Use `match` for structural dispatch on shapes, not as a plain `if/elif` replacement.

```python
match event:
    case {"type": "click", "x": int(x), "y": int(y)}:
        handle_click(x, y)
    case {"type": "key", "key": str(key)}:
        handle_key(key)
    case _:
        raise UnknownEventError(event)
```

## Modern typing

```python
# Bad
from typing import Dict, List, Optional, TypeVar, Union
T = TypeVar("T")
def first(items: List[T]) -> Optional[T]: ...

# Good
def first[T](items: Sequence[T]) -> T | None: ...

type JsonValue = str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]
```

## Overrides and constants

```python
from typing import Final, override

MAX_RETRIES: Final = 3

class FileStore(Store):
    @override
    def save(self, item: Item) -> None: ...
```

## Walrus operator

Use only when it removes duplication and stays readable.

```python
if (match := PATTERN.search(text)) is not None:
    return match.group(1)
```

## Dict merge and string affixes

```python
config = defaults | overrides
host = url.removeprefix("https://")  # Not url[8:] or url.replace(...)
```

## Attribute annotations (PEP 526)

```python
class Session:
    def __init__(self, url: str) -> None:
        self.url = url                                   # Inferred: no annotation
        self.connections: list[sqlite3.Connection] = []  # Empty collection: annotate
        self.last_error: str | None = None               # Union: annotate
```

## Positional-only and keyword-only (PEP 570, 3102)

```python
# value: name is not part of the contract; digits: optional; strict: flag
def round_to(value: float, /, digits: int = 2, *, strict: bool = False) -> float: ...
```

## Literal vs Enum (PEP 586)

```python
# Good: small closed set, no behavior
def set_mode(mode: Literal["read", "write"]) -> None: ...

# Use Enum when values are reused across modules or carry behavior
```

## TypedDict at boundaries and typed kwargs (PEP 589, 655, 692)

```python
class RequestOptions(TypedDict):
    timeout: float
    retries: NotRequired[int]

def fetch(url: str, **options: Unpack[RequestOptions]) -> bytes: ...

# Bad: def fetch(url: str, **options: Any) -> bytes: ...
```

## Annotated metadata (PEP 593)

```python
type Meters = Annotated[float, "meters"]
```

## Self (PEP 673)

```python
class QueryBuilder:
    def where(self, clause: LiteralString) -> Self:
        self._clauses.append(clause)
        return self

@dataclass(slots=True, frozen=True)
class Circle:
    radius: float

    @classmethod
    def from_diameter(cls, diameter: float) -> Self:
        return cls(diameter / 2)
```

## Signature-preserving decorators (PEP 612)

```python
# Bad: def logged(func: Callable[..., Any]) -> Callable[..., Any]: ...

# Good
def logged[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        logger.debug("calling %r", func)  # Callable has no guaranteed __name__
        return func(*args, **kwargs)

    return wrapper
```

## Type narrowing (PEP 742)

```python
from typing_extensions import TypeIs  # typing.TypeIs on 3.13+

# Narrowed type must be compatible with the input: list is invariant, Sequence is not
def is_str_list(values: Sequence[object]) -> TypeIs[Sequence[str]]:
    return all(isinstance(v, str) for v in values)
```

## Deprecation (PEP 702)

```python
from typing_extensions import deprecated  # warnings.deprecated on 3.13+

@deprecated("Use fetch() instead.")
def old_fetch(url: str) -> bytes: ...
```

## LiteralString for queries (PEP 675)

```python
# Bad: user input interpolated into SQL
conn.execute(f"SELECT * FROM users WHERE id = {user_id}")

# Good: literal query, data as bound parameters
query: LiteralString = "SELECT * FROM users WHERE id = ?"
conn.execute(query, (user_id,))
```

## Annotations evaluation (PEP 563, 649)

```python
# Bad on 3.12+: breaks runtime annotation readers (Pydantic, FastAPI, dataclass tools)
from __future__ import annotations

# Good: quote only forward references
class Node:
    def add(self, child: "Node") -> None: ...
```

## finally (PEP 765)

```python
# Bad: swallows exceptions raised in try
try:
    process()
finally:
    return result

# Good
try:
    process()
finally:
    cleanup()
return result
```
