# Structure

## No structure yet

```
tests/
├── unit/
│   ├── conftest.py          # Fixtures of this type only
│   └── orders/              # Mirrors the package from here on
│       └── test_pricing.py
└── integration/
    ├── conftest.py
    └── orders/
        └── test_repository.py
```

- Create only activated types, each with its first real test. No empty folders.
- No `tests/conftest.py`: shared fixtures couple the types. Duplicate a small builder instead.
- No `__init__.py`: `importlib` mode allows repeated file names between types.

```toml
[dependency-groups]
test-unit = ["pytest", "pytest-cov", "pytest-randomly", "diff-cover"]
test-integration = ["pytest", "pytest-cov", "testcontainers"]

[tool.pytest.ini_options]
addopts = ["--import-mode=importlib", "--strict-markers", "--strict-config"]
testpaths = ["tests/unit", "tests/integration"]
```

- `testpaths`: activated types that run on any developer machine. Leave out `e2e` and `performance`; run them by path.
- No package manager with groups: one requirements file per type.
- Package not installed in the environment: add `pythonpath = ["src"]`.

## Commands

```bash
uv run --group test-unit pytest tests/unit
uv run --group test-integration pytest tests/integration
```

A dedicated skill may define a fuller command for its type; use that one in CI.

Give each type its own CI job: fast types on every change, `e2e` before release, `performance` on a schedule.

## Existing structure

| Found | Do |
| --- | --- |
| Folders by type | Add the new type next to them, with their naming |
| Folders by module (`tests/orders/`) | Keep them. Separate the new type with a marker, or a folder inside each module if the project does that |
| Loose files in `tests/` | Leave them. Create the folder only for the new type and offer, separately, to classify the old ones |
| `unittest` | `pytest` runs those tests; do not rewrite them |
| Shared `tests/conftest.py` | Keep it; put new fixtures in the folder of the new type |

- Adding `--import-mode=importlib` to an existing suite can break imports between test files. Run the suite before and after; revert if it does.
- A failing suite before starting: report it first. Do not build on red tests.
