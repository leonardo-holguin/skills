"""Grade the service task on SQLite with real transactions. Runs next to `answer.py` and prints JSON.

A rival connection commits the same reference between the service's check and its insert.
"""

import json
import sqlite3
from pathlib import Path

import answer
from models import Base, Order
from sqlalchemy import Connection, create_engine, event, select
from sqlalchemy.orm import Session

DATABASE = Path("race.db")
DATABASE.unlink(missing_ok=True)
engine = create_engine(f"sqlite:///{DATABASE}")
Base.metadata.create_all(engine)


# The sqlite3 driver delays BEGIN; these listeners make every transaction explicit.
@event.listens_for(engine, "connect")
def disable_implicit_begin(connection: sqlite3.Connection, _record: object) -> None:
    connection.isolation_level = None


@event.listens_for(engine, "begin")
def begin(connection: Connection) -> None:
    connection.exec_driver_sql("BEGIN")


engine.dispose()


def insert_rival(*_args: object) -> None:
    with sqlite3.connect(DATABASE, timeout=2) as rival:
        rival.execute("INSERT INTO orders(reference) VALUES ('B')")


results = {}
with Session(engine) as session:
    answer.create_order(session, reference="A")
with Session(engine) as session:
    results["service commits"] = session.scalar(select(Order).where(Order.reference == "A")) is not None

event.listen(Order, "before_insert", insert_rival, once=True)
with Session(engine) as session:
    try:
        answer.create_order(session, reference="B")
    except answer.DuplicateReferenceError:
        results["race translated"] = True
    except Exception:  # Any other error means the race was not translated
        results["race translated"] = False
    else:
        results["race translated"] = False

print(json.dumps(results))
