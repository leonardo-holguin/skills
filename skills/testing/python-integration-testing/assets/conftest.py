"""Real services for the integration tests only. Keep the sections the project uses."""

from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import boto3
import httpx
import pytest
from alembic import command
from alembic.config import Config
from pymongo.database import Database
from redis import Redis
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session
from testcontainers.community.mongodb import MongoDbContainer
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import HttpWaitStrategy

from shop.orders import Base

# --- HTTP APIs


@pytest.fixture(scope="session")
def httpserver_listen_address() -> tuple[str, int]:
    """Address of `pytest-httpserver`; `localhost` adds two seconds on Windows."""
    return ("127.0.0.1", 0)


# --- PostgreSQL


@pytest.fixture(scope="session")
def alembic_config() -> Iterator[Config]:
    """Alembic configuration that points to an empty PostgreSQL container."""
    with PostgresContainer("postgres:17-alpine", driver="psycopg") as postgres:
        config = Config("alembic.ini")
        config.set_main_option("sqlalchemy.url", postgres.get_connection_url())
        yield config


@pytest.fixture(scope="session")
def engine(alembic_config: Config) -> Iterator[Engine]:
    """Engine whose schema was created by the migrations, as in production."""
    command.upgrade(alembic_config, "head")
    url = alembic_config.get_main_option("sqlalchemy.url") or ""
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """Session that is rolled back; `commit()` only releases a savepoint."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def committed_engine(engine: Engine) -> Iterator[Engine]:
    """Engine for real commits and concurrency; tables are emptied afterwards."""
    yield engine
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


# --- Redis


@pytest.fixture(scope="session")
def redis_server() -> Iterator[Redis]:
    """Client of a Redis container."""
    with RedisContainer("redis:8-alpine") as container:
        yield container.get_client()


@pytest.fixture
def redis(redis_server: Redis) -> Iterator[Redis]:
    """Redis that is emptied after each test."""
    yield redis_server
    redis_server.flushdb()


# --- MongoDB


@pytest.fixture(scope="session")
def mongo_server() -> Iterator[MongoDbContainer]:
    """MongoDB container."""
    with MongoDbContainer("mongo:8.0") as container:
        yield container


@pytest.fixture
def mongo(mongo_server: MongoDbContainer) -> Iterator[Database[dict[str, Any]]]:
    """Database created for a single test."""
    with mongo_server.get_connection_client() as client:
        name = f"test_{uuid4().hex}"
        yield client[name]
        client.drop_database(name)


# --- AWS (moto server: no account, no IAM checks)


@pytest.fixture(scope="session")
def aws_url() -> Iterator[str]:
    """Address of the AWS emulator."""
    container = (
        DockerContainer("motoserver/moto:5.2.7")
        .with_exposed_ports(5000)
        .waiting_for(HttpWaitStrategy(5000, "/moto-api/"))
    )
    with container:
        host = container.get_container_host_ip()
        yield f"http://{host}:{container.get_exposed_port(5000)}"


@pytest.fixture
def aws(aws_url: str) -> Iterator[boto3.Session]:
    """AWS session with fake credentials; the emulator is reset after each test."""
    yield boto3.Session(
        aws_access_key_id="test",
        aws_secret_access_key="test",  # noqa: S106 - Never real credentials
        region_name="eu-west-1",
    )
    httpx.post(f"{aws_url}/moto-api/reset").raise_for_status()
