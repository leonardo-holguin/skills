# Input and leaks

## Protected fields

```python
@pytest.mark.parametrize(
    "extra", [{"role": "admin"}, {"id": 3}, {"active": False}, {"password_hash": "x"}]
)
def test_protected_field_is_not_saved(
    extra: dict[str, object], client: TestClient, headers: HeadersOf, store: Store
) -> None:
    """A user cannot edit fields that the form does not offer."""
    before = vars(store.users[1]).copy()

    client.patch("/me", headers=headers("owner"), json={"name": "Ana"} | extra)

    field = next(iter(extra))
    assert vars(store.users[1])[field] == before[field]
```

Check the stored data, not only the answer.

## Text that reaches something

| Destination | Send | Expect |
| --- | --- | --- |
| SQL | `' OR 1=1 --`, `%' UNION SELECT ... --`, and a column name in the sort parameter | Literal search; unknown sort column rejected |
| File path | `../x`, `..\x`, absolute path, symbolic link | 404, and nothing outside the folder |
| Upload | Wrong type with an allowed extension, too large, name with `../` | Rejected; stored with a generated name |
| URL requested by the server | List below | No request is made |
| Command | `; id`, `$(id)`, value starting with `-` | Treated as one argument |
| HTML | `<script>`, `" onload=` | Escaped in the page |
| Language model | Text that asks to use another user's data | The tool still checks the permissions of the user |
| Any list | `limit=1000000`, huge body | Maximum applied |

```python
@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1/",
        "https://localhost/",
        "https://[::1]/",
        "https://[::ffff:127.0.0.1]/",
        "https://10.0.0.5/",
        "https://169.254.169.254/latest/meta-data/",  # Cloud credentials
        "https://2130706433/",  # 127.0.0.1 as a number
        "https://1.1.1.1@127.0.0.1/",
        "http://1.1.1.1/",
        "file:///etc/passwd",
    ],
)
def test_internal_address_is_not_requested(
    url: str, client: TestClient, headers: HeadersOf, fetched: list[str]
) -> None:
    """The server never calls its own network for a user."""
    response = client.post("/hooks", headers=headers("owner"), json={"url": url})

    assert fetched == []
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
```

- Replace the function that makes the request with one that records the address: the assertion is that nothing was requested.
- Redirects: a public address that redirects to an internal one must not be followed.
- These are fixed examples that fail when a protection disappears. They are not a search for new vulnerabilities.

## Leaks

```python
def test_failure_hides_details(
    client: TestClient,
    headers: HeadersOf,
    store: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unexpected error gives no internal text."""

    def fail(_text: str) -> list[str]:
        message = "internal-detail"
        raise RuntimeError(message)

    monkeypatch.setattr(store, "search", fail)

    response = client.get("/products", headers=headers("owner"))

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert "internal-detail" not in response.text
    assert "Traceback" not in response.text


def test_logs_have_no_secrets(
    client: TestClient,
    token: Callable[..., str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Neither a valid nor a rejected token is written."""
    valid, rejected = token("owner"), token("owner", aud="another-app")

    for value in (valid, rejected):
        client.get("/orders/7", headers={"Authorization": f"Bearer {value}"})

    assert "authentication rejected" in caplog.text  # The logs are being captured
    for secret in (valid, rejected):
        assert secret not in caplog.text
```

- Starlette's test client raises server errors by default: create it with `raise_server_exceptions=False`.
- Assert the exact set of fields of each answer with personal data, so that a new column does not appear by itself.
- Confirm that the log test captures something; otherwise it passes with empty logs.
- Run with the production configuration: debug mode off, documentation pages as decided in the matrix.
