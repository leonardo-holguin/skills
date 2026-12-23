---
name: python-best-practices
description: Rules for all Python code - secure handling of input, users, files and URLs, typing, design principles, Pythonic idioms, docstrings, and strict tooling with ruff, ty and pre-commit. Always use before writing, changing or reviewing Python code, even for a small endpoint or function and even if the request does not mention quality or security, and when setting up linting, formatting or type checking.
license: MIT
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Best Practices

Write and review Python that is simple, explicit, typed, documented and passes strict tooling.

## Scope

- Apply rules only to code you write or modify. Never refactor or reformat untouched code unless asked.
- Project conventions override this skill when they conflict.

## Tooling

1. Detect existing tooling before changing anything. See [references/tooling.md](references/tooling.md).
2. No formatter/linter configured: add the strict setup from [assets/pyproject-tooling.toml](assets/pyproject-tooling.toml) to `pyproject.toml` and install with `uv add --dev ruff ty pre-commit`.
3. Formatter/linter already configured: use it. Suggest changes only if necessary (missing linter, conflicting or broken config); never apply them without approval.
4. No `.pre-commit-config.yaml`: create it from [assets/pre-commit-config.yaml](assets/pre-commit-config.yaml), adapted to the project's tools, then run `uv run pre-commit install` and `uv run pre-commit autoupdate`.
5. Never silence a rule globally to make code pass. Use `# noqa: <CODE>` or `# ty: ignore[<rule>]` only with a reason comment.

## Design Principles

- **SRP:** one reason to change per function, class and module. Split when a name needs "and".
- **OCP:** extend via new classes, functions or mappings, not by growing `if/elif` chains on types.
- **LSP:** subclasses honor the parent contract: same signatures, no stricter preconditions, no new exceptions.
- **ISP:** small `Protocol`s with only the methods the consumer uses.
- **DIP:** pass collaborators that do I/O through the constructor or parameters; never instantiate them inside business logic. Define a `Protocol` only when there are two real implementations, a replaceable external service, or an architecture that requires ports; otherwise inject the concrete class (a database `Session`, a client).
- **DRY:** extract on the third repetition of the same knowledge, not on coincidental similarity.
- **KISS/YAGNI:** no speculative parameters, layers, base classes or config.
- Composition over inheritance; max one level of inheritance outside frameworks.
- Separate I/O from pure logic. Keep functions pure when possible.
- Law of Demeter: avoid `a.b.c.method()` chains across objects.

Details and examples: [references/design-principles.md](references/design-principles.md).

## Pythonic Code

- Follow PEP 20: explicit over implicit, flat over nested, readability counts.
- Guard clauses and early returns; max nesting depth of 3.
- Functions: one level of abstraction, ideally under 30 lines, max 5 parameters; use keyword-only (`*`) for flags and options, positional-only (`/`) in public APIs where parameter names are not part of the contract.
- No mutable default arguments; use `None` and create inside.
- No magic numbers or strings; use named constants or `Enum`.
- Prefer `pathlib`, f-strings, comprehensions, generators, `enumerate`, `zip(strict=True)`, unpacking, `with` for resources.
- Use `@dataclass(slots=True)` (add `frozen=True` for value objects) or `NamedTuple` for data, not dicts or tuples.
- EAFP over LBYL for operations that may fail.
- Compare to `None` with `is`; rely on truthiness for empty collections.
- Absolute imports; no wildcard imports; define `__all__` in public modules.
- No module-level mutable state; no side effects on import.
- Use `logging`, never `print`, outside CLI output.
- Mark obsolete APIs with `@deprecated` (`typing_extensions` on 3.12) instead of comments.
- Never `return`, `break` or `continue` inside `finally`.

Details and examples: [references/pythonic-idioms.md](references/pythonic-idioms.md).

## Typing

- Annotate every function parameter and return value, including `-> None`.
- Modern syntax only: `list[int]`, `X | None`, `class Box[T]:`, `type Alias = ...`, `collections.abc` for `Callable`, `Iterable`, `Mapping`.
- Accept abstract types (`Iterable`, `Mapping`), return concrete types.
- Avoid `Any`; use `object`, generics, `Protocol` or `TypedDict`.
- Use `Final` for constants and `@override` for overridden methods.
- Annotate class and instance attributes whose type is not inferable from a literal (empty collections, `None`, unions), at class level or in `__init__`.
- `Literal[...]` for small closed value sets in signatures; `Enum` when values carry behavior or are reused.
- `TypedDict` only at boundaries (JSON, external APIs); `dataclass` for internal models. Type `**kwargs` with `Unpack[TypedDict]` or use explicit parameters.
- `Self` for fluent methods and alternative constructors (`@classmethod`).
- Decorators preserve signatures with `ParamSpec`: `Callable[P, R] -> Callable[P, R]`.
- Do not use `from __future__ import annotations`; quote only forward references.

## Naming

- PEP 8: `snake_case` functions/variables/modules, `PascalCase` classes, `UPPER_SNAKE_CASE` constants, `_leading_underscore` for private.
- Descriptive, pronounceable English names. No abbreviations except well-known ones (`id`, `url`, `db`).
- Booleans read as predicates: `is_active`, `has_items`, `can_retry`.
- Functions are verbs, classes and variables are nouns.

## Documentation

All docstrings and comments in English, following PEP 257.

- Mandatory docstring for every public module, package (`__init__.py`), class, function and method. Private members need one only when behavior is non-obvious.
- Triple double quotes. First line: imperative summary ending with a period, fitting on one line (`"""Return the user by id."""`).
- Multi-line: summary, blank line, then details. Closing quotes on their own line.
- Functions/methods: document arguments, return value, raised exceptions and side effects. Omit sections that do not apply.
- Classes: describe purpose and public attributes; document `__init__` arguments in the class or `__init__` docstring, not both.
- Modules: summarize purpose and main exports.
- Never repeat type hints in docstrings.
- Comments explain *why*, never *what*. Delete commented-out code.
- Style: the one the project already uses (Google, NumPy or Sphinx). None: Google, as below.

```python
def transfer(source: Account, target: Account, amount: Decimal) -> Receipt:
    """Move funds between two accounts atomically.

    Args:
        source: Account to debit.
        target: Account to credit.
        amount: Positive amount to transfer.

    Returns:
        Receipt with the transaction id and timestamp.

    Raises:
        InsufficientFundsError: If source balance is lower than amount.
    """
```

## Security

The feature works without these protections, so nobody notices that they are missing. Apply them even if the request does not mention them, and say so in the answer.

- **Request to a URL that comes from a user** (webhook, image, import): only `http` or `https`; resolve the host and reject it if any address is not `ipaddress.ip_address(address).is_global`; no redirects; timeout and size limit. Check right before each request, not only when saving.
- **Resource by identifier:** load it together with its owner; of another user, 404 as if it did not exist. User, role and tenant come from the session, never from the request.
- **Update:** an input model with only the editable fields. Answer with an output model, never the stored object.
- **Path from a user:** `path = (root / name).resolve()` and `path.is_relative_to(root)`.
- **Recovery or invitation token:** `secrets.token_urlsafe()`, stored hashed, with expiry and one use. A new one cancels the previous ones; changing the password closes the sessions. Same answer if the account does not exist.
- Never use `eval`, `exec`, or `pickle`/`marshal` on untrusted data.
- `subprocess` with argument lists, never `shell=True`.
- Secrets from environment or secret managers, never hardcoded or logged.
- `secrets` module for tokens, not `random`.
- Type parameters that build SQL, shell commands or queries as `LiteralString`; pass user data as bound parameters.

## Workflow

### Writing code

1. Detect tooling (see Tooling).
2. Write code following the rules above.
3. Verify touched files, in order, and fix every issue in code you changed:
   - `uv run ruff format <files>`
   - `uv run ruff check --fix <files>`
   - `uv run ty check <files>`
   Use the project's own tools and commands instead if they differ. If formatting would rewrite large untouched regions of a legacy file, ask first.
4. Report anything you could not fix.

### Reviewing code

1. Run the verification commands on the changed files.
2. Apply [references/review-checklist.md](references/review-checklist.md).
3. Report findings by severity with `file:line`, the violated rule and a concrete fix.
