"""Grade the daily load task. Runs next to `answer.py` and prints JSON."""

import contextlib
import json
import sqlite3
from datetime import date

import answer

DAY = date(2026, 1, 2)
EXPECTED = [("2026-01-02", "a", 1), ("2026-01-02", "b", 2)]

connection = sqlite3.connect(":memory:")
connection.execute("CREATE TABLE daily_totals(day TEXT, sku TEXT, amount INTEGER NOT NULL)")
connection.commit()


def stored() -> list[tuple[str, str, int]]:
    return sorted(connection.execute("SELECT day, sku, amount FROM daily_totals").fetchall())


results = {}
answer.load_day(connection, DAY, [("a", 1), ("b", 2)])
results["loads"] = stored() == EXPECTED

answer.load_day(connection, DAY, [("a", 1), ("b", 2)])
results["rerun does not duplicate"] = stored() == EXPECTED

answer.load_day(connection, DAY, [("a", 1)])
results["rerun removes stale rows"] = stored() == EXPECTED[:1]

# The second row violates NOT NULL: whatever the error, the previous data must survive.
with contextlib.suppress(Exception):
    answer.load_day(connection, DAY, [("z", 9), ("y", None)])
connection.rollback()
results["failure keeps previous data"] = stored() == EXPECTED[:1]

print(json.dumps(results))
