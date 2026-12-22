"""Every cell of the permission matrix, and no operation outside it."""

import copy
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient

from shop.store import Store
from shop.web import app

MATRIX = tomllib.loads(
    Path(__file__).with_name("permissions.toml").read_text(encoding="utf-8")
)
ACTORS = {"anonymous", "owner", "other", "admin"}
CELLS = [(op, actor, code) for op, row in MATRIX.items() for actor, code in row.items()]
FIRST_ERROR = 400

# A valid request per operation: an invalid one would be rejected for another reason
VALID: dict[str, dict[str, Any]] = {
    "PATCH /me": {"json": {"name": "New name"}},
    "GET /files": {"params": {"name": "manual.txt"}},
    "POST /hooks": {"json": {"url": "https://1.1.1.1/hook"}},
}


def state(store: Store) -> object:
    """Return a copy of everything that a request could change."""
    return copy.deepcopy((store.users, store.orders))


@pytest.mark.parametrize(("operation", "actor", "expected"), CELLS)
def test_cell(  # noqa: PLR0913, PLR0917
    operation: str,
    actor: str,
    expected: int,
    client: TestClient,
    headers: Callable[[str], dict[str, str]],
    store: Store,
    fetched: list[str],
) -> None:
    """The actor gets the approved answer, and a rejection changes nothing."""
    method, path = operation.split(" ")
    before = state(store)

    response = client.request(
        method,
        path.format(order_id=7),
        headers=headers(actor),
        **VALID.get(operation, {}),
    )

    assert response.status_code == expected
    if expected >= FIRST_ERROR:
        assert state(store) == before
        assert fetched == []


def test_every_operation_is_in_the_matrix() -> None:
    """A new endpoint needs a decision about who can use it."""
    operations = {
        f"{method} {route.path}"
        for route in iter_route_contexts(app.routes)
        for method in (route.methods or {"MOUNT"}) - {"HEAD", "OPTIONS"}
    }

    assert operations == set(MATRIX)


def test_every_row_is_complete() -> None:
    """No actor is left without an answer."""
    incomplete = [name for name, row in MATRIX.items() if set(row) != ACTORS]

    assert incomplete == []


def test_foreign_and_missing_look_the_same(
    client: TestClient, headers: Callable[[str], dict[str, str]]
) -> None:
    """The answer does not reveal that the order of another customer exists."""
    foreign = client.get("/orders/7", headers=headers("other"))
    missing = client.get("/orders/999", headers=headers("other"))

    assert (foreign.status_code, foreign.json()) == (
        missing.status_code,
        missing.json(),
    )
