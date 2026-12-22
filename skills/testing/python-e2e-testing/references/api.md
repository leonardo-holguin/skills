# API

```python
@pytest.mark.essential
def test_customer_buys_and_sees_the_order(
    signed_in_api: httpx.Client, httpserver: HTTPServer
) -> None:
    """FLOW-01: buy a product and find the order in the list."""
    httpserver.expect_request("/charges").respond_with_json({"id": "ch_1"})

    created = signed_in_api.post("/api/orders", json={"product": "Mug"})

    assert created.status_code == 201
    orders = signed_in_api.get("/api/orders").json()
    assert orders == [{"id": created.json()["id"], "product": "Mug", "cents": 500}]
```

- Go through the whole flow, with the cookies or tokens a real client would use.
- Check status, the fields a client depends on, and that a later read shows the change.
- Send literal JSON. Never import the application's models: a renamed field must break the test.
- Do not repeat every validation error; integration tests do that.
- Asynchronous result: poll the public status with a limit and a clear message.

```python
def wait_for_status(api: httpx.Client, url: str, expected: str) -> None:
    """Wait until the resource reaches a status, ten seconds at most."""
    limit = time.monotonic() + 10
    while (status := api.get(url).json()["status"]) != expected:
        assert time.monotonic() < limit, f"{url} is still {status}"
        time.sleep(0.2)
```
