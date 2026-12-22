"""Start the production image for the end-to-end tests only."""

import os
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from playwright.sync_api import Page
from pytest_httpserver import HTTPServer
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import HttpWaitStrategy

# Adapt to the project: the same commands as production
IMAGE = os.environ.get("E2E_IMAGE", "shop:latest")
PORT = 8000
MIGRATE = "python -m shop.db"
READY_PATH = "/health"
LOG = Path("e2e-logs/app.log")


@dataclass(frozen=True)
class Account:
    """Customer created for a single test."""

    email: str
    password: str


HOST = "host.docker.internal"  # The test machine, seen from the container


@pytest.fixture(scope="session")
def httpserver_listen_address() -> tuple[str, int]:
    """Address reachable from the application container."""
    return ("0.0.0.0", 0)  # noqa: S104 - Only during the tests


@pytest.fixture(scope="session")
def app_environment(make_httpserver: HTTPServer) -> Iterator[dict[str, str]]:
    """Provide the settings: own database and no real third parties."""
    with PostgresContainer("postgres:17-alpine", driver="psycopg") as postgres:
        yield {
            "DATABASE_URL": postgres.get_connection_url(host=HOST),
            "PAYMENTS_URL": f"http://{HOST}:{make_httpserver.port}",
        }


def app_container(environment: dict[str, str]) -> DockerContainer:
    """Return the production image with the test settings, not started."""
    container = DockerContainer(IMAGE).with_kwargs(extra_hosts={HOST: "host-gateway"})
    for name, value in environment.items():
        container = container.with_env(name, value)
    return container


@pytest.fixture(scope="session")
def base_url(app_environment: dict[str, str]) -> Iterator[str]:
    """Address of the running application; Playwright uses it for relative URLs."""
    with app_container(app_environment).with_command(MIGRATE) as migration:
        result = migration.get_wrapped_container().wait(timeout=60)
        assert result["StatusCode"] == 0, migration.get_logs()
    app = (
        app_container(app_environment)
        .with_exposed_ports(PORT)
        .waiting_for(HttpWaitStrategy(PORT, READY_PATH))
    )
    with app:
        yield f"http://{app.get_container_host_ip()}:{app.get_exposed_port(PORT)}"
        LOG.parent.mkdir(exist_ok=True)
        LOG.write_bytes(b"".join(app.get_logs()))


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
