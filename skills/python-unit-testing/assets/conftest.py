"""Fixtures and guards for the unit tests only."""

import socket
from typing import NoReturn

import pytest


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail when a unit test opens a connection instead of replacing the dependency.

    Drivers written in C (psycopg, for example) do not use these functions.
    """

    def blocked(*args: object, **_kwargs: object) -> NoReturn:
        message = f"unit test tried to use the network: {args[:2]}"
        raise RuntimeError(message)

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
