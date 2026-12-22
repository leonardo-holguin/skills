# Access and sessions

## Fixtures

Replace only storage and outgoing requests. Sign real tokens with a test key:

```python
@pytest.fixture
def token() -> Callable[..., str]:
    """Return a function that signs a token; arguments replace its claims."""

    def sign(
        user: str, key: str = KEY, algorithm: str = "HS256", **claims: object
    ) -> str:
        valid = {
            "sub": str(USERS[user]),
            "aud": "shop",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        }
        payload = {k: v for k, v in (valid | claims).items() if v is not None}
        return jwt.encode(payload, key, algorithm=algorithm)

    return sign
```

## Permissions

- Lists and searches: create data of two owners and check that each one receives only their own. Totals, exports and filters too.
- Identifiers in the body, query or headers (`customer_id`, `tenant_id`) count like those in the path: send somebody else's.
- Nested resources: `/orders/<mine>/items/<of another order>`.
- Several tenants: `other` belongs to another tenant, and an administrator of one tenant has no power in another.
- Background tasks, WebSockets, GraphQL and webhooks need the same decisions. Add rows with their own name and a test for each.

### Finding every operation

| Framework | List |
| --- | --- |
| FastAPI | `iter_route_contexts(app.routes)`. `app.routes` alone hides the ones added with `include_router` in recent versions; if the function does not exist, `app.routes` is complete |
| Flask | `app.url_map.iter_rules()` |
| Django | Walk `get_resolver().url_patterns`, `include` too |

Check it once: add a hidden route in a router and confirm that the test fails. OpenAPI is not enough, because it omits `include_in_schema=False`.

## Tokens

```python
@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"exp": datetime.now(UTC) - timedelta(hours=1)}, id="expired"),
        pytest.param({"exp": None}, id="without expiry"),
        pytest.param({"aud": "another-app"}, id="for another application"),
        pytest.param({"sub": "999"}, id="unknown user"),
        pytest.param({"key": "another-key-of-at-least-32-characters"}, id="other key"),
    ],
)
def test_invalid_token_is_rejected(
    change: dict[str, object], client: TestClient, token: Callable[..., str]
) -> None:
    """A token that fails any check gives no access."""
    assert status(client, token("owner", **change)) == HTTPStatus.UNAUTHORIZED


def test_unsigned_token_is_rejected(
    client: TestClient, token: Callable[..., str]
) -> None:
    """The token does not choose its own algorithm."""
    unsigned = token("owner", key="", algorithm="none")

    assert status(client, unsigned) == HTTPStatus.UNAUTHORIZED


def test_disabled_user_loses_access(
    client: TestClient, token: Callable[..., str], store: Store
) -> None:
    """A token issued before disabling the account stops working."""
    issued = token("owner")
    assert status(client, issued) == HTTPStatus.OK

    store.users[1].active = False

    assert status(client, issued) == HTTPStatus.UNAUTHORIZED
```

- Also: signature kept with changed content, and session unusable after signing out or changing the password.
- Role changed: the next request uses the new one.
- Cookies: `HttpOnly`, `Secure`, `SameSite`; forms protected against requests from other sites (CSRF).
- Password reset and invitations: single use, expiry, and the same answer whether or not the account exists.
- Sign-in attempts limited: after N failures, 429 or the agreed answer.
- External identity provider: sign with a test key and give the application its public key. Never accept tokens without a signature "only in tests".
