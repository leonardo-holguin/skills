# Review Checklist

Review only changed code. Severity: **high** (bug, security, broken contract), **medium** (design, maintainability), **low** (style, naming, docs).

## Tooling

- [ ] Formatter, linter and type checker pass on changed files
- [ ] No new global ignores; every `noqa`/`ty: ignore` has a code and a reason

## Design

- [ ] Each function/class has a single responsibility
- [ ] No growing `if/elif` chains on types or strings that should be a mapping or polymorphism
- [ ] Subclasses honor parent contracts
- [ ] I/O collaborators injected, not instantiated inside logic; `Protocol` only with a real second implementation, a replaceable service or a port
- [ ] No duplicated knowledge; no premature abstraction
- [ ] No speculative parameters, layers or config
- [ ] I/O separated from pure logic
- [ ] No deep attribute chains across objects

## Pythonic code

- [ ] Guard clauses; nesting depth at most 3
- [ ] Functions short, single level of abstraction, at most 5 parameters, flags keyword-only
- [ ] No mutable default arguments
- [ ] No magic numbers/strings
- [ ] `pathlib`, f-strings, `with`, comprehensions, `enumerate`, `zip(strict=True)` used where applicable
- [ ] Data modeled with dataclasses/`NamedTuple`/`Enum`, not raw dicts or tuples
- [ ] No wildcard imports, module-level mutable state or import side effects
- [ ] `logging` instead of `print`
- [ ] Obsolete APIs marked with `@deprecated`
- [ ] No `return`/`break`/`continue` in `finally`

## Typing

- [ ] All parameters and returns annotated
- [ ] Modern syntax (`list[int]`, `X | None`, PEP 695 generics)
- [ ] No unjustified `Any`
- [ ] `Final` for constants, `@override` on overrides
- [ ] Non-inferable class/instance attributes annotated
- [ ] `Literal` for closed value sets; `TypedDict` only at boundaries
- [ ] No untyped `**kwargs`
- [ ] Decorators preserve signatures with `ParamSpec`
- [ ] No `from __future__ import annotations`

## Naming and documentation

- [ ] PEP 8 naming; descriptive English names; boolean predicates
- [ ] Docstrings on every public module, package, class, function and method
- [ ] PEP 257 format: imperative one-line summary with period; args, returns, raises and side effects documented
- [ ] Types not repeated in docstrings
- [ ] Comments explain why; no commented-out code
- [ ] All docstrings and comments in English

## Security

- [ ] No `eval`/`exec`/`pickle` on untrusted data
- [ ] No `shell=True`
- [ ] No hardcoded or logged secrets
- [ ] `secrets` used for tokens
- [ ] SQL/command builders accept `LiteralString`; user data passed as bound parameters
