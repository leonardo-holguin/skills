"""Fail when the domain or application layer imports a third-party or I/O module."""

import ast
import sys
from pathlib import Path

import pytest

PACKAGE = "shop"  # Replace with the project's import package
ROOT = Path(__file__).parents[1] / "src" / PACKAGE
ALLOWED_THIRD_PARTY: frozenset[str] = frozenset()  # Justify every addition
IO_MODULES = frozenset(
    {"http", "logging", "os", "shutil", "socket", "sqlite3", "subprocess", "urllib"}
)
FORBIDDEN_BY_LAYER = {
    "domain": IO_MODULES | {"asyncio"},
    "application": IO_MODULES - {"logging"},
}


def imported_modules(path: Path) -> set[str]:
    """Return the top-level names of all absolute imports in a file."""
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules |= {alias.name.partition(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module.partition(".")[0])
    return modules


@pytest.mark.parametrize("layer", sorted(FORBIDDEN_BY_LAYER))
def test_core_imports_only_pure_modules(layer: str) -> None:
    """Core layers depend on the standard library, minus I/O, and the package itself."""
    files = [*ROOT.glob(f"{layer}/**/*.py"), *ROOT.glob(f"{layer}.py")]
    assert files, f"No files found for layer {layer!r}; check PACKAGE and ROOT"
    allowed = (
        sys.stdlib_module_names | ALLOWED_THIRD_PARTY | {PACKAGE}
    ) - FORBIDDEN_BY_LAYER[layer]
    violations = {
        str(path.relative_to(ROOT)): sorted(extra)
        for path in files
        if (extra := imported_modules(path) - allowed)
    }
    assert violations == {}
