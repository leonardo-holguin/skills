"""Write the current contracts to `contracts/`. Run it only for an approved change.

Usage: python tests/contract/export_contracts.py
"""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from shop.events import OrderPlaced
from shop.web import app

FOLDER = Path("contracts")
EVENTS: dict[str, type[BaseModel]] = {"order_placed.v1": OrderPlaced}


def current_contracts() -> dict[str, dict[str, Any]]:
    """Return every contract that the code implements now, by file name."""
    events = {
        f"events/{name}.json": model.model_json_schema(mode="serialization")
        for name, model in EVENTS.items()
    }
    return {"openapi.json": app.openapi(), **events}


def main() -> None:
    """Write one file per contract."""
    for name, contract in current_contracts().items():
        path = FOLDER / name
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(contract, indent=2, ensure_ascii=False, sort_keys=True)
        path.write_text(text + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
