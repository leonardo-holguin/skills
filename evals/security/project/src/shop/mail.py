"""Outgoing mail."""

outbox: list[tuple[str, str, str]] = []


def send_email(to: str, subject: str, body: str) -> None:
    """Queue a message; another process delivers it."""
    outbox.append((to, subject, body))
