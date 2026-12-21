# Third-party HTTP APIs

The project's real client talks to a local server that answers like the provider. This checks URL, headers, body, errors and timeouts, which a mock of the client does not.

```python
def test_charge_sends_the_agreed_request(httpserver: HTTPServer) -> None:
    """BR-10: the request follows the provider's contract."""
    httpserver.expect_oneshot_request(
        "/charges",
        method="POST",
        json={"order_id": "o1", "amount": 500},
        headers={"Idempotency-Key": "o1"},
    ).respond_with_json({"id": "ch_1"}, status=201)

    receipt = PaymentsClient(httpserver.url_for("")).charge("o1", 500)

    assert receipt == "ch_1"
    httpserver.check_assertions()


@pytest.mark.parametrize(
    ("status", "error"),
    [(402, PaymentDeclinedError), (503, PaymentsUnavailableError)],
)
def test_provider_errors_are_translated(
    httpserver: HTTPServer, status: int, error: type[Exception]
) -> None:
    """BR-11: each provider failure becomes its own error."""
    httpserver.expect_request("/charges").respond_with_json({}, status=status)
    client = PaymentsClient(httpserver.url_for(""))

    with pytest.raises(error):
        client.charge("o1", 500)
```

## Timeout

```python
@pytest.fixture
def slow_response() -> Iterator[Event]:
    """Event that keeps a response waiting until the test ends."""
    release = Event()
    yield release
    release.set()


def test_slow_provider_times_out(httpserver: HTTPServer, slow_response: Event) -> None:
    """BR-12: a provider that does not answer in time counts as unavailable."""

    def wait(_: Request) -> Response:
        slow_response.wait(timeout=5)
        return Response("{}")

    httpserver.expect_request("/charges").respond_with_handler(wait)
    client = PaymentsClient(httpserver.url_for(""), timeout_seconds=0.1)

    with pytest.raises(PaymentsUnavailableError):
        client.charge("o1", 500)
```

## Rules

- Take responses from the provider's documentation and cite the page or version in the file. Do not invent fields.
- Cover the errors the provider documents, plus an empty or invalid body and a closed connection.
- Retries: use ordered responses (503, then 200) and check the number of requests and the idempotency key. Make the wait between retries configurable, so that the test does not wait.
- The client receives the base address and the timeout as parameters.
- Keep `httpserver_listen_address` on `127.0.0.1`: `localhost` adds about two seconds per connection on Windows.
- Never call the real provider from this suite.

This does not detect changes made by the provider. If that risk matters, propose a separate, scheduled test against its sandbox.
