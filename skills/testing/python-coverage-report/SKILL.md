---
name: python-coverage-report
description: Gather the coverage of every test type of a Python project (unit, integration, contract) in one report with coverage.py. Shows each type against its own minimum, modules that no type covers, largest gaps, changed lines and exclusions, in the terminal, HTML, Markdown for GitHub Actions and XML for SonarQube. Use when asking for a coverage report or summary, what is not tested, why the combined figure hides gaps, publishing coverage in CI or a pull request, or sending it to SonarQube.
license: MIT
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Coverage Report

Gather and explain the coverage that each test type already measured. This skill does not write tests.

## Rules

- Each type is judged by its own minimum. **The combined figure is information, never a requirement:** 63% in unit tests and 96% in contract tests can add up to 93%.
- What blocks: the minimum of each type, and 90% of the changed lines.
- A type without data is "not run". Never show it as 0%, never leave it out.
- The report reads data and never runs tests. Data older than the code is marked as outdated: offer to run that type again.
- Never lower a minimum, add an exclusion or a `# pragma: no cover` to improve the figure. Every exclusion has a reason next to it and appears in the report.
- Coverage can be "ok" while tests fail, because failed tests also run lines. State the result of the tests next to the figure, and never call it passing if one fails.
- Coverage shows which code no test runs, not that the tests are good. Say so if the user takes the figure as proof.
- Never send coverage to an external service unless the project already uses it or the user asks.
- `pytest`, `coverage` or the data missing: stop, show the error and ask. Never estimate a figure.

## When Not to Use

One suite without types: `pytest --cov --cov-branch --cov-report=term-missing`, `coverage html` and `diff-cover` are enough. Do not reorganize the tests for the report.

## Set up

1. List the folders in `tests/` and which ones have a `coverage.toml`. A type that is not measured by lines (end-to-end, security) has none; the report says so.
2. Each `coverage.toml` needs its own data file under `[tool.coverage.run]`; without it, each type overwrites the previous one:

   ```toml
   branch = true
   relative_files = true          # Same paths on every machine
   data_file = ".coverage.unit"   # .coverage.<folder name>
   context = "unit"               # The HTML shows which type covers each line
   ```

   It also needs `fail_under`, and the reason of each `omit` entry as a comment on its line.
3. Copy [assets/coverage_report.py](assets/coverage_report.py) to `tests/coverage_report.py`. Adjust `SOURCE` if the code is not in `src/`.
4. Add `coverage` and `diff-cover` to the development dependencies, and `.coverage*`, `htmlcov/` and `coverage.xml` to `.gitignore`. Exclude `.coveragerc` from that pattern if the project has one.
5. Register the project command, with its task runner; none: `poethepoet`.

   ```toml
   [tool.poe.tasks.coverage-report]
   help = "Coverage of every test type already run"
   cmd = "python tests/coverage_report.py --html htmlcov"
   ```

   A `test-all` command exists: add `coverage-report` as its last step.

Pipeline, pull requests or SonarQube: [references/publish.md](references/publish.md).

## Run

Run the commands of the types first, complete: a run with `-k` replaces the data of the whole type.

| Option | Effect |
| --- | --- |
| `--html htmlcov` | Line by line, with the types that cover each line |
| `--markdown FILE` | Appends the summary to a file |
| `--xml FILE` | Cobertura format, for SonarQube and others |
| `--base REF` | Reference for changed lines; `origin/main` by default |
| `--strict` | Also fails for types not run or outdated. Use it in the pipeline |

## Explain

Order the answer by risk, not by percentage:

1. Types below their minimum, not run or outdated.
2. Files in no type. With a reason (wiring), only mention them; without one, propose the type that should cover them.
3. Largest gaps. Read those lines and say what behavior is unprotected: money, permissions and data loss first.
4. Exclusions without a reason, or that contain logic.
5. One next step: which rule to test, in which type. Do not write tests to fill lines.

Never run `coverage combine` by hand without `--keep`: it deletes the data of each type.
