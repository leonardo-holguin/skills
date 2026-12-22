# Test measurements

SonarQube runs no tests: it reads the files that they leave. Three settings say where:

| Setting | File | Provides |
| --- | --- | --- |
| `sonar.python.coverage.reportPaths` | `reports/coverage.xml` | Lines and branches |
| `sonar.python.xunit.reportPath` | `reports/junit-*.xml` | Number of tests, failed, skipped, time |
| `sonar.python.ruff.reportPaths` | `reports/ruff.json` | Findings of `ruff` as issues |

## What each type sends

| Type | Results | Coverage |
| --- | --- | --- |
| Unit, integration, contract | Yes | Yes, joined in one file |
| End-to-end, security, architecture | Yes | No: they are not measured by lines |
| Performance | Only those run with `pytest` | No |
| Load with Locust, comparison of contracts | No: their exit code blocks the pipeline | No |

## Results

Add to the project command of each type (`test-unit`, `test-integration`...):

```bash
pytest tests/unit ... --junitxml=reports/junit-unit.xml
```

One name per type; with the same name, each run deletes the previous one. A type that was not run leaves its old file: delete `reports/` before starting.

## Coverage

- `tests/coverage_report.py` exists (skill `python-coverage-report`): `python tests/coverage_report.py --xml reports/coverage.xml`. It joins the types with relative paths, which the scanner needs inside a container.
- Only one suite: `pytest --cov=src --cov-branch --cov-report=xml:reports/coverage.xml`, with `relative_files = true`.
- Repeat in `sonar.coverage.exclusions` the files that the tests exclude for a stated reason; otherwise SonarQube counts them as uncovered.

## Ruff

```bash
ruff check src --output-format json --output-file reports/ruff.json --exit-zero
```

- It uses the rules of the project. The free editions see little in Python: with `ruff` and its `S` rules, injected commands and written passwords also appear.
- `--exit-zero` only here. The normal check of the project must still fail.

## In one command

```toml
[tool.poe.tasks.sonar-reports]
help = "Tests, coverage and ruff for SonarQube"
sequence = [
    "test-unit",
    "test-integration",
    { cmd = "python tests/coverage_report.py --xml reports/coverage.xml" },
    { cmd = "ruff check src --output-format json --output-file reports/ruff.json --exit-zero" },
]
ignore_fail = "return_non_zero"
```

List the active types of the project.

## What SonarQube does not show

- **The figure per type.** It receives one coverage and one number of tests. The minimum of each type is checked in the project, not in SonarQube.
- **Failed tests in the gate.** The default one ignores them. The user can add conditions on `test_failures`, `test_errors` and overall `coverage` to the project's gate, or let the tests block the pipeline before the scanner.
