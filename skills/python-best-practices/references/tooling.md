# Tooling

## Detect existing tools

| Tool | Signals |
| --- | --- |
| Ruff | `[tool.ruff]` in `pyproject.toml`, `ruff.toml`, `.ruff.toml` |
| Black | `[tool.black]`, `black` in dev dependencies |
| isort | `[tool.isort]`, `.isort.cfg` |
| Flake8 | `.flake8`, `[flake8]` in `setup.cfg` or `tox.ini` |
| Pylint | `[tool.pylint]`, `.pylintrc` |
| YAPF / autopep8 | `[tool.yapf]`, `.style.yapf`, `[tool.autopep8]` |
| mypy | `[tool.mypy]`, `mypy.ini`, `[mypy]` in `setup.cfg` |
| Pyright | `[tool.pyright]`, `pyrightconfig.json` |
| ty | `[tool.ty]`, `ty.toml` |
| pre-commit | `.pre-commit-config.yaml` |
| Runner | `Makefile`, `justfile`, `noxfile.py`, `tox.ini`, `[tool.poe]`, CI workflows |

Prefer the project's runner commands (`make lint`, `just check`, `nox -s lint`) over raw tool calls.

## Decision rules

| Situation | Action |
| --- | --- |
| Nothing configured | Add [../assets/pyproject-tooling.toml](../assets/pyproject-tooling.toml), install `ruff ty pre-commit` as dev deps |
| Formatter and linter configured | Use them as-is |
| Formatter without linter | Suggest adding `ruff check` with project-compatible rules; wait for approval |
| Type checker configured (mypy, Pyright) | Use it; do not add ty |
| No type checker, other tools present | Suggest ty; wait for approval |
| Project does not use uv | Use its manager (`poetry run`, `pdm run`, activated venv); without one, `uvx ruff` / `uvx ty` |

## Commands

```bash
uv run ruff format <files>          # Format
uv run ruff check --fix <files>     # Lint and autofix
uv run ruff check --statistics      # Summarize violations
uv run ruff rule <CODE>             # Explain a rule
uv run ty check <files>             # Type check
uv run pre-commit run --all-files   # Run all hooks
```

## Strict config notes

- `select = ["ALL"]` enables every stable rule. New Ruff releases may add rules; fix or explicitly ignore them on upgrade.
- `convention = "pep257"` disables pydocstyle rules that conflict with PEP 257.
- `COM812` and `ISC001` are ignored because they conflict with `ruff format`.
- `CPY001` is ignored: copyright headers are a legal policy; enable it only if the project requires them.
- `D` applies to `tests/` too: each test has a one-line docstring with the behavior or rule it checks, not a repetition of its name.
- Per-file ignores in `tests/` keep `assert`, literal values and `__init__.py`-less test folders valid.
- Justify every added ignore with an inline comment.
