# REST API

## The API follows its document

```python
@schema.parametrize()
@settings(max_examples=25, deadline=None, derandomize=True)
def test_api_follows_its_document(case: schemathesis.Case) -> None:
    """Every operation accepts and returns what the document promises."""
    case.call_and_validate()
```

```python
schema = schemathesis.openapi.from_asgi("/openapi.json", app)
```

- `derandomize=True`: the blocking test sends the same requests every time, so it never fails for an unrelated change. Search for new failures apart, on a schedule, with a copy without it and `max_examples=500`.
- Generates valid and invalid requests for every operation and checks status, headers and body.
- Replace the services with in-memory versions that contain known elements, so that both `200` and `404` occur:

```python
@pytest.fixture(autouse=True)
def _in_memory_services() -> Iterator[None]:
    """Replace the services behind the API: only its shape is under test."""
    orders = InMemoryOrders()
    app.dependency_overrides[get_orders] = lambda: orders
    yield
    app.dependency_overrides.clear()
```

- A failure is usually an incomplete document. Correct the declaration, not the test:

| Failure | Usual correction |
| --- | --- |
| Undocumented status code | Declare it in `responses`. FastAPI answers 400 to a body that is not valid JSON and documents only 422 |
| Server error | A real bug: report it |
| Valid request rejected | A limit applied in the code and missing in the schema |
| `true` accepted as a number | Pydantic converts it. Reject only booleans with a `BeforeValidator`; `strict=True` also rejects `1.0`, which JSON Schema allows. It changes what clients can send: ask |
| Response does not match | Missing or wrong `response_model` |

- Not FastAPI: load the file with `schemathesis.openapi.from_path` and call the application with its test client or address.
- Authentication: give the test client a valid test identity. Do not disable it in the application.
- Never run it against production: it creates data.

## Compare versions

`check_breaking.py` uses `oasdiff`. It blocks errors; read its warnings too (new enumeration values, for example).

## Withdraw

1. Mark it with `deprecated=True` and communicate the date.
2. Measure use until it reaches zero.
3. Remove it with the approved exception.
