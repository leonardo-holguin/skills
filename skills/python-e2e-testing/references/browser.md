# Browser

Playwright with `pytest-playwright`. Install the browser once: `playwright install chromium`.

```python
@pytest.mark.essential
def test_customer_signs_in(page: Page, account: Account) -> None:
    """FLOW-02: the form opens a session. Only this test uses it."""
    page.goto("/sign-in")

    page.get_by_label("Email").fill(account.email)
    page.get_by_label("Password").fill(account.password)
    page.get_by_role("button", name="Sign in").click()

    expect(page.get_by_text(f"Signed in as {account.email}")).to_be_visible()


@pytest.mark.essential
def test_customer_buys_a_product(signed_in_page: Page, httpserver: HTTPServer) -> None:
    """FLOW-03: a bought product appears in the customer's orders."""
    httpserver.expect_request("/charges").respond_with_json({"id": "ch_1"})
    signed_in_page.goto("/")

    signed_in_page.get_by_role("button", name="Buy Mug").click()

    expect(signed_in_page.get_by_role("heading", name="My orders")).to_be_visible()
    expect(signed_in_page.get_by_role("listitem")).to_have_text(["Mug - 5.00"])


def test_declined_card_creates_no_order(
    signed_in_page: Page, httpserver: HTTPServer
) -> None:
    """FLOW-04: a declined payment is explained and leaves no order."""
    httpserver.expect_request("/charges").respond_with_json({}, status=402)
    signed_in_page.goto("/")

    signed_in_page.get_by_role("button", name="Buy Mug").click()

    expect(signed_in_page.get_by_role("alert")).to_have_text("Payment declined")
    signed_in_page.get_by_role("link", name="My orders").click()
    expect(signed_in_page.get_by_text("No orders yet")).to_be_visible()
```

## Session

- One test signs in through the real form. The rest use `signed_in_page`, which gets the session from the API in the same browser context.
- No API for the session: sign in through the form once per test worker and reuse `storage_state`, only if tests do not change that account.
- Never write a session file inside the repository.

## Selectors, in this order

1. `get_by_role` with its name.
2. `get_by_label`, `get_by_text`.
3. `get_by_test_id`, when the text changes or repeats.

Never CSS classes, XPath or positions (`nth`). An element that can only be found that way usually lacks a label: propose adding it, because it also fails users of screen readers.

## Waits

- `expect(...)` waits and retries; plain `assert page.is_visible()` does not.
- Actions wait for the element by themselves. No `wait_for_timeout` nor `networkidle`.
- Limits longer than the default need a reason.

## Structure

- Helper functions per task when steps repeat (`add_to_cart(page, "Mug")`). Page objects only when several tests share complex screens.
- Chromium by default. Other browsers and mobile sizes only for flows where the user confirms they matter.
- No comparison of full screenshots, unless the user asks for visual tests.
