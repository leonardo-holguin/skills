"""Start the whole application for the end-to-end tests only."""

import os
import socket
import subprocess
import sys
import time
from collections.abc import Generator, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from playwright.sync_api import Page
from pytest_httpserver import HTTPServer
from testcontainers.community.postgres import PostgresContainer

# Adapt to the project: the same commands as production
MIGRATE = [sys.executable, "-m", "shop.db"]
SERVE = [sys.executable, "-m", "uvicorn", "shop.web:app", "--port", "{port}"]
READY_PATH = "/health"
START_LIMIT_SECONDS = 30
LOG = Path("e2e-logs/app.log")  # Not in test-results/: Playwright empties it


@dataclass(frozen=True)
class Account:
    """Customer created for a single test."""

    email: str
    password: str


@pytest.fixture(scope="session")
def httpserver_listen_address() -> tuple[str, int]:
    """Address of the local server that replaces third-party APIs."""
    return ("127.0.0.1", 0)


@pytest.fixture(scope="session")
def app_environment(make_httpserver: HTTPServer) -> Iterator[dict[str, str]]:
    """Provide the settings: own database and no real third parties."""
    with PostgresContainer("postgres:17-alpine", driver="psycopg") as postgres:
        yield {
            "DATABASE_URL": postgres.get_connection_url(),
            "PAYMENTS_URL": make_httpserver.url_for("").rstrip("/"),
        }


@pytest.fixture(scope="session")
def base_url(app_environment: dict[str, str]) -> Iterator[str]:
    """Address of the running application; Playwright uses it for relative URLs."""
    env = os.environ | app_environment
    subprocess.run(MIGRATE, env=env, check=True, timeout=60)  # noqa: S603
    with socket.create_server(("127.0.0.1", 0)) as free:
        port = free.getsockname()[1]
    command = [part.format(port=port) for part in SERVE]
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=log)  # noqa: S603
        try:
            url = f"http://127.0.0.1:{port}"
            _wait_until_ready(process, url + READY_PATH)
            yield url
        finally:
            process.terminate()
            process.wait(timeout=10)


def _wait_until_ready(process: subprocess.Popen[bytes], url: str) -> None:
    """Return when the application answers; fail with its log if it does not."""
    limit = time.monotonic() + START_LIMIT_SECONDS
    while process.poll() is None and time.monotonic() < limit:
        try:
            if httpx.get(url, timeout=2).is_success:
                return
        except httpx.TransportError:
            pass
        time.sleep(0.1)
    pytest.fail(f"the application did not start:\n{_log_tail()}", pytrace=False)


def _log_tail(lines: int = 30) -> str:
    """Return the last lines of the application log."""
    if not LOG.exists():
        return ""
    return "\n".join(LOG.read_text(encoding="utf-8").splitlines()[-lines:])


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport() -> Generator[
    None, pytest.TestReport, pytest.TestReport
]:
    """Add the application log to the report of each failed test."""
    report = yield
    if report.failed and (tail := _log_tail()):
        report.sections.append(("Application log", tail))
    return report


@pytest.fixture
def api(base_url: str) -> Iterator[httpx.Client]:
    """HTTP client that keeps cookies during one test."""
    with httpx.Client(base_url=base_url, timeout=10) as client:
        yield client


@pytest.fixture
def account(api: httpx.Client) -> Account:
    """Account of this test only, created through the public API."""
    account = Account(f"{uuid4().hex}@example.com", "correct horse")
    api.post("/api/accounts", json=asdict(account)).raise_for_status()
    return account


@pytest.fixture
def signed_in_api(api: httpx.Client, account: Account) -> httpx.Client:
    """HTTP client with the session of this test's account."""
    api.post("/api/session", json=asdict(account)).raise_for_status()
    return api


@pytest.fixture
def signed_in_page(page: Page, account: Account) -> Page:
    """Browser page with a session obtained through the API, without the form."""
    response = page.request.post("/api/session", data=asdict(account))
    assert response.ok
    return page
