# Consuming the API of others

## One consumer, provider with a published document

1. Save the provider's OpenAPI in `contracts/providers/<name>.json`, with its version and date.
2. Check that the answers of the local server used in integration tests are valid for that document. Otherwise those tests describe an API that does not exist.
3. Update the copy on a schedule and compare it with `oasdiff breaking old.json new.json`.

`check_breaking.py` compares only the project's own contracts; it ignores that folder.

## Several teams: Pact

Each consumer states what it needs, and the provider checks it before publishing. Propose it only when consumers and provider are in different repositories, both teams accept it and somebody maintains the broker.

```python
def test_order_can_be_read(tmp_path: Path) -> None:
    """The consumer reads the identifier and the total of an order."""
    pact = Pact("mobile", "orders").with_specification("V4")
    (
        pact.upon_receiving("a request for an existing order")
        .given("order 7 exists")
        .with_request("GET", "/orders/7")
        .will_respond_with(200)
        .with_body({"id": match.integer(7), "total_cents": match.integer(500)})
    )

    with pact.serve() as server:
        order = httpx.get(f"{server.url}/orders/7").json()

    assert order["total_cents"] == 500
    pact.write_file(tmp_path)
    assert (tmp_path / "mobile-orders.json").exists()
```

- Ask only for the fields that the consumer uses; `match` compares types, not values.
- The provider verifies with `pact.Verifier` against its running application, and prepares each state (`given`).
- Both share contracts through a Pact Broker. Ask before sending anything to an external service.
