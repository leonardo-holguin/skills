"""Transactional outbox and idempotent consumer for SQLAlchemy.

Broker-independent. Add both tables to the project's migrations.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, JsonValue
from sqlalchemy import DateTime, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from shop.db import Base  # Replace with the project's declarative base

logger = logging.getLogger(__name__)


class Envelope(BaseModel):
    """Transport format shared by every event."""

    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    type: str
    version: int = 1
    occurred_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    correlation_id: str
    data: dict[str, JsonValue]


class EventPublisher(Protocol):
    """Send one event to the broker; raise on failure."""

    def publish(self, envelope: Envelope) -> None:
        """Return only when the broker has accepted the event."""


class OutboxEvent(Base):
    """Event stored in the same transaction as the change it announces."""

    __tablename__ = "outbox_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    body: Mapped[str]
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )


class ProcessedEvent(Base):
    """Marks an event as handled by one consumer."""

    __tablename__ = "processed_events"

    consumer: Mapped[str] = mapped_column(primary_key=True)
    event_id: Mapped[UUID] = mapped_column(primary_key=True)


def add_to_outbox(session: Session, envelope: Envelope) -> None:
    """Store an event; the caller commits it together with its change."""
    session.add(OutboxEvent(body=envelope.model_dump_json()))


def relay_outbox(
    session_factory: sessionmaker[Session],
    publisher: EventPublisher,
    *,
    batch_size: int = 50,
) -> int:
    """Publish pending events and return how many were sent.

    Stops at the first failure and keeps the rest pending. A crash before the
    commit publishes events again, so consumers must be idempotent.
    """
    query = (
        select(OutboxEvent)
        .where(OutboxEvent.published_at.is_(None))
        .order_by(OutboxEvent.id)
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    )
    sent = 0
    with session_factory() as session:
        for row in session.scalars(query).all():
            try:
                publisher.publish(Envelope.model_validate_json(row.body))
            except Exception:
                logger.exception("Outbox publish failed", extra={"outbox_id": row.id})
                break
            row.published_at = datetime.now(UTC)
            sent += 1
        session.commit()
    return sent


def handle_once(
    session_factory: sessionmaker[Session],
    consumer: str,
    envelope: Envelope,
    handler: Callable[[Session, Envelope], None],
) -> bool:
    """Run the handler and mark the event in one transaction.

    The handler must not commit. Returns False if the event was already handled.
    """
    with session_factory() as session:
        session.add(ProcessedEvent(consumer=consumer, event_id=envelope.id))
        try:
            session.flush()  # The primary key also blocks concurrent duplicates
        except IntegrityError:
            return False
        handler(session, envelope)
        session.commit()
    return True
