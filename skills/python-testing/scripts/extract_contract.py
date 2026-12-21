"""Print the public contract of Python modules without their implementation.

Usage: python extract_contract.py FILE [FILE ...]

Keeps imports, public signatures, class fields, type aliases and docstrings.
Drops function bodies, comments, private names and the values of constants.
Standard library only. The files are parsed, never imported or executed.
"""

import ast
import sys
from pathlib import Path

Function = ast.FunctionDef | ast.AsyncFunctionDef
KEPT_DUNDERS = {"__init__", "__call__", "__enter__", "__exit__", "__aenter__", "__aexit__", "__iter__", "__len__"}
FIELD_CLASS_HINTS = {
    "dataclass",
    "define",
    "frozen",
    "BaseModel",
    "NamedTuple",
    "TypedDict",
    "Enum",
    "StrEnum",
    "IntEnum",
}
ELLIPSIS = ast.Expr(ast.Constant(...))


def is_public(name: str) -> bool:
    return not name.startswith("_") or name in KEPT_DUNDERS


def docstring(node: ast.Module | ast.ClassDef | Function) -> list[ast.stmt]:
    return node.body[:1] if ast.get_docstring(node, clean=False) is not None else []


def names_in(nodes: list[ast.expr]) -> set[str]:
    found = {n.id for node in nodes for n in ast.walk(node) if isinstance(n, ast.Name)}
    return found | {n.attr for node in nodes for n in ast.walk(node) if isinstance(n, ast.Attribute)}


def strip_function(node: Function) -> Function:
    node.body = [*docstring(node), ELLIPSIS]
    return node


def strip_class(node: ast.ClassDef) -> ast.ClassDef:
    keeps_values = bool(names_in([*node.bases, *node.decorator_list]) & FIELD_CLASS_HINTS)
    node.body = [*docstring(node), *strip_body(node.body, keeps_values=keeps_values)] or [ELLIPSIS]
    return node


def strip_assignment(node: ast.Assign | ast.AnnAssign, *, keeps_values: bool) -> ast.stmt | None:
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    if not all(isinstance(t, ast.Name) and is_public(t.id) for t in targets):
        return None
    if not keeps_values and node.value is not None:
        node.value = ast.Constant(...)
    return node


def strip_body(body: list[ast.stmt], *, keeps_values: bool) -> list[ast.stmt]:
    result: list[ast.stmt] = []
    for node in body:
        match node:
            case ast.Import() | ast.ImportFrom() | ast.TypeAlias():
                result.append(node)
            case ast.FunctionDef() | ast.AsyncFunctionDef() if is_public(node.name):
                result.append(strip_function(node))
            case ast.ClassDef() if is_public(node.name):
                result.append(strip_class(node))
            case ast.Assign() | ast.AnnAssign():
                if stripped := strip_assignment(node, keeps_values=keeps_values):
                    result.append(stripped)
    return result


def contract(source: str) -> str:
    """Return the source of the module reduced to its public contract."""
    module = ast.parse(source)
    module.body = [*docstring(module), *strip_body(module.body, keeps_values=False)]
    return ast.unparse(module)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    for argument in sys.argv[1:]:
        print(f"# --- {Path(argument).as_posix()}\n{contract(Path(argument).read_text(encoding='utf-8'))}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
