"""The MCP server respects the policy, the tokens and the permissions of the API.

Adapt the imports, the names of the operations and `issue_token`, a function of the
tests that signs a token accepted by the API. The orders are of the sample application.
"""

import socket
import threading
import time
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from typing import Any

import httpx
import httpx2
import pytest
import uvicorn
from fastapi import FastAPI
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from shop.main import create_app
from tests.tokens import issue_token

pytestmark = pytest.mark.anyio
START_SECONDS = 10
ANSWERS = {"Accept": "application/json, text/event-stream"}
LIST_TOOLS = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}


@pytest.fixture
def anyio_backend() -> str:
    """Run the asynchronous tests with asyncio."""
    return "asyncio"


@contextmanager
def running(environment: str) -> Generator[tuple[FastAPI, str]]:
    """Serve the application on a free port; return it with the address of its MCP."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"http://127.0.0.1:{port}/mcp"
    app = create_app(environment=environment, mcp_url=url)
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    limit = time.monotonic() + START_SECONDS
    while not server.started:
        if not thread.is_alive() or time.monotonic() > limit:
            pytest.fail("The application did not start")
        time.sleep(0.02)
    try:
        yield app, url
    finally:
        server.should_exit = True
        thread.join()


@pytest.fixture(scope="module")
def staging() -> Iterator[tuple[FastAPI, str]]:
    """Application where writing is allowed."""
    with running("staging") as started:
        yield started


async def use(url: str, token: str, tool: str, **arguments: object) -> tuple[bool, Any]:
    """Call a tool; return if it was refused, and the content or the message."""
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(url, http_client=http)) as client,
    ):
        result = await client.call_tool(tool, arguments)
    if result.is_error:
        return True, str(result.content[0])
    return False, result.structured_content


async def tools(url: str, token: str) -> set[str]:
    """Return the names of the available tools."""
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(url, http_client=http)) as client,
    ):
        return {tool.name for tool in (await client.list_tools()).tools}


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"exp": 1}, 401),
        ({"aud": "https://other.example.com"}, 401),
        ({"scope": "other"}, 403),
    ],
    ids=["expired", "another audience", "without scope"],
)
def test_rejects_invalid_tokens(
    staging: tuple[FastAPI, str], changes: dict[str, Any], status: int
) -> None:
    """A token must be current, for this server and with its scope."""
    _, url = staging
    token = issue_token("ana", **({"aud": url} | changes))

    response = httpx.post(
        url, json=LIST_TOOLS, headers=ANSWERS | {"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == status


def test_requires_a_token(staging: tuple[FastAPI, str]) -> None:
    """Nobody reads the contract without identifying themselves."""
    _, url = staging

    response = httpx.post(url, json=LIST_TOOLS, headers=ANSWERS)

    assert response.status_code == 401


async def test_describes_with_complete_schemas(staging: tuple[FastAPI, str]) -> None:
    """The assistant receives body and errors without following references."""
    _, url = staging

    refused, content = await use(
        url, issue_token("ana", aud=url), "describe_operation", operation="create_order"
    )

    assert not refused
    assert content["access"] == "write"
    assert "quantity" in str(content["definition"]["requestBody"])
    assert "$ref" not in str(content)


async def test_hides_internal_operations(staging: tuple[FastAPI, str]) -> None:
    """A hidden operation looks like one that does not exist."""
    _, url = staging

    refused, message = await use(
        url, issue_token("ana", aud=url), "describe_operation", operation="get_costs"
    )

    assert refused
    assert "There is no operation" in message


async def test_reads_with_the_permissions_of_the_person(
    staging: tuple[FastAPI, str],
) -> None:
    """The order of another person answers 404, as in the API."""
    _, url = staging
    token = issue_token("ana", aud=url)

    _, own = await use(
        url, token, "read_operation", operation="get_order", parameters={"order_id": 1}
    )
    _, other = await use(
        url, token, "read_operation", operation="get_order", parameters={"order_id": 2}
    )

    assert (own["status"], other["status"]) == (200, 404)


@pytest.mark.parametrize(
    "value", ["mug/costs", "mug%2Fcosts", "..", "mug?x=1", "mug\\costs", ""]
)
async def test_values_cannot_change_the_route(
    staging: tuple[FastAPI, str], value: str
) -> None:
    """A path value never reaches another operation."""
    _, url = staging

    refused, message = await use(
        url,
        issue_token("ana", aud=url),
        "read_operation",
        operation="get_product",
        parameters={"name": value},
    )

    assert refused
    assert "slashes" in message


@pytest.mark.parametrize(
    ("tool", "operation", "scope"),
    [
        ("read_operation", "create_order", "mcp mcp:write"),
        ("write_operation", "delete_all_orders", "mcp mcp:write"),
        ("write_operation", "create_order", "mcp"),
    ],
    ids=["write through read", "not in the policy", "without write scope"],
)
async def test_refuses_what_is_not_allowed(
    staging: tuple[FastAPI, str], tool: str, operation: str, scope: str
) -> None:
    """The data does not change when the call is refused."""
    app, url = staging
    before = dict(app.state.orders)

    refused, _ = await use(
        url, issue_token("ana", aud=url, scope=scope), tool, operation=operation
    )

    assert refused
    assert app.state.orders == before


async def test_writes_what_the_policy_allows(staging: tuple[FastAPI, str]) -> None:
    """The API validates and saves the order with its owner."""
    app, url = staging
    token = issue_token("ana", aud=url, scope="mcp mcp:write")

    _, wrong = await use(
        url,
        token,
        "write_operation",
        operation="create_order",
        body={"product": "mug", "quantity": 0},
    )
    _, created = await use(
        url,
        token,
        "write_operation",
        operation="create_order",
        body={"product": "mug", "quantity": 1},
    )

    assert (wrong["status"], created["status"]) == (422, 201)
    assert app.state.orders[created["body"]["id"]]["owner"] == "ana"


async def test_production_does_not_write() -> None:
    """Where the policy does not allow writing, the tool does not exist."""
    with running("production") as (_, url):
        available = await tools(url, issue_token("ana", aud=url, scope="mcp mcp:write"))

    assert "read_operation" in available
    assert "write_operation" not in available
