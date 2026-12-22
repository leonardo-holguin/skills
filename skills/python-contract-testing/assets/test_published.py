"""The code implements the contracts published in the repository."""

import json
import runpy
from pathlib import Path

import pytest

FOLDER = Path("contracts")
EXPORT = runpy.run_path(str(Path(__file__).with_name("export_contracts.py")))
CURRENT = EXPORT["current_contracts"]()


@pytest.mark.parametrize("name", CURRENT)
def test_contract_is_the_published_one(name: str) -> None:
    """A change of contract must be deliberate: approve it, then export it."""
    published = json.loads((FOLDER / name).read_text(encoding="utf-8"))

    assert CURRENT[name] == published


def test_no_published_contract_disappears() -> None:
    """A contract with consumers is retired on purpose, never by accident."""
    published = {
        path.relative_to(FOLDER).as_posix()
        for path in FOLDER.rglob("*.json")
        if not {"examples", "providers"} & set(path.parts)
    }

    assert published == set(CURRENT)
