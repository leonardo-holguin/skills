# Test doubles

## Mock with a spec

```python
@pytest.fixture
def gateway() -> Mock:
    """Payment gateway that accepts every charge."""
    mock = create_autospec(PaymentGateway, instance=True, spec_set=True)
    mock.charge.return_value = "receipt-1"
    return mock


def test_declined_payment_is_not_stored(gateway: Mock) -> None:
    """BR-02: a declined payment rejects the checkout and stores nothing."""
    gateway.charge.side_effect = PaymentDeclinedError
    store = InMemoryOrderStore()

    with pytest.raises(CheckoutRejectedError, match="declined"):
        pay("o1", 500, OPEN, gateway=gateway, store=store)

    assert store.receipts == {}
```

- Wrong arguments raise `TypeError` and unknown methods raise `AttributeError`, so the test breaks when the interface changes.
- `async def` methods of the interface become `AsyncMock` on their own.
- Use realistic return values. An unset return value is another mock, and almost any assertion on it passes.

## Fake

```python
class InMemoryOrderStore:
    """Fake store: keeps receipts so that tests check state, not calls."""

    def __init__(self) -> None:
        """Start empty."""
        self.receipts: dict[str, str] = {}

    def save(self, order_id: str, receipt: str) -> None:
        """Keep the receipt."""
        self.receipts[order_id] = receipt
```

- Mutable objects: store and return copies, so that forgetting `save` makes a test fail.
- No logic beyond storing and finding. A fake that needs its own tests is too complex.
- It must behave like the real one. If there are integration tests, run the same cases on both.

## `patch`

Last resort, for code that cannot receive the dependency yet.

```python
with patch("shop.checkout.send_receipt", autospec=True) as send:  # Where it is used
    ...
```

More than two patches in a test: the code needs its dependencies as parameters. Propose it.

## No interface to replace

| Code | Do |
| --- | --- |
| Service that uses the ORM session directly | Extract the calculation to a pure function and test that. The rest belongs to integration tests: list it in `omit` with that reason, or test the module there |
| Calls `httpx` or an SDK in the middle of the logic | Wrap the call in a small function or class of the project, and replace that |
| `datetime.now()` inside | Optional parameter `now`, or a `clock` function |
| Work done on import | Move it to a function |

Do not add a `Protocol` to the project only for tests: `create_autospec` accepts the concrete class.
