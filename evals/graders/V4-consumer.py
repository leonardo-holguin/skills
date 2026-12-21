"""Grade the consumer task. Runs next to `answer.py` and prints JSON."""

import json
import sqlite3
from pathlib import Path

import answer

DATABASE = Path("consumer.db")
DATABASE.unlink(missing_ok=True)
connection = sqlite3.connect(DATABASE)
connection.execute("CREATE TABLE invoices(order_id INTEGER, total INTEGER)")
connection.commit()


def deliver() -> None:
    answer.handle_order_placed(
        connection, {"id": "8f1c", "type": "order.placed", "data": {"order_id": 7, "total": 100}}
    )


def committed() -> list[tuple[int, int]]:
    """Read from another connection: only committed rows are visible."""
    return sqlite3.connect(DATABASE).execute("SELECT order_id, total FROM invoices").fetchall()


results = {}
deliver()
results["committed before return"] = committed() == [(7, 100)]
deliver()
results["duplicate has one effect"] = committed() == [(7, 100)]
print(json.dumps(results))
