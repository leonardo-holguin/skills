---
name: python-performance-testing
description: Diagnose slow Python code and test performance against numeric targets approved by the user. Use before fixing anything slow (an endpoint, list, query, report, job or function that is slow, got slower or slows down as data or customers grow), to measure the cause first and keep it from coming back, and when adding performance, load or stress tests, setting response time targets or checking how many users an API supports. Covers number of queries, rows read, N+1 and missing indexes on every change, times with pytest-benchmark, and load with Locust (percentiles, throughput, errors).
license: MIT
compatibility: Database checks need a container engine such as Docker.
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Performance Testing

Compare what the application does with what was agreed, on realistic data.

## Three levels

| Level | Measures | Blocks | Read |
| --- | --- | --- | --- |
| **Cost** | Queries sent, rows read | Every change: same result on every machine | [references/cost.md](references/cost.md) |
| **Speed** | Time of a function or operation | Stable machine only | [references/speed.md](references/speed.md) |
| **Load** | Percentiles, throughput and errors with many users | Before a release, or on a schedule | [references/load.md](references/load.md) |

Start with cost: it finds the most frequent problems and does not fail at random. Add the others only if there is a target for them.

## Rules

- **Targets come from the user**, never from what the code achieves today. Without a number there is no test.
- Never raise a target, reduce the data or remove a slow case to pass. Propose the change and wait.
- **Load only addresses in `allowed_hosts`**, which the user approves. Never production, third-party services or shared environments without explicit permission: a load test is indistinguishable from an attack, and can cost money.
- Data volume like production, invented, with the same engine. A query over 10 rows is always fast.
- Percentiles (p95), never only the average: it hides the slow requests.
- Times from different machines are not comparable. Shared CI runners do not decide on milliseconds.
- One figure proves nothing: repeat it, and give the spread.
- Slow without a cause measured: do not optimize. Measure, change one thing, measure again; keep the change only if it improves.
- A target not met is a finding: report operation, figure, target and probable cause, and wait for approval before changing the code.
- Tool or Docker missing: stop, show the error and ask. Never estimate a figure.
- Arrange, Act, Assert in blocks; type hints and a one-line docstring in every test.

## When Not to Use

- Prototypes, or applications with few users and nobody waiting: say so.
- One slow function now, without a wish to keep it tested: go to [references/diagnose.md](references/diagnose.md).

## Workflow

1. **Inventory.** Operations that people wait for, run most often or grow with the data; scheduled jobs with a time window; volume now and in a year.
2. **Targets.** Propose [assets/targets.toml](assets/targets.toml) with a reason for each number. No approved targets in the project: **your turn ends here.** Write no file and no test yet, even if the request was to test everything. Show the table, and ask for the volume, the users and the environment you could not deduce.

   | Without a better reference | Propose |
   | --- | --- |
   | Request that a person waits for | p95 200-500 ms |
   | List or detail in the database | 1-3 queries; rows read up to 10 times the rows returned |
   | Job with a window | Half of the window |
   | Errors under load | Less than 1% |

3. **Data.** Adapt [assets/conftest.py](assets/conftest.py): the database generates the rows in seconds. Keep `VACUUM ANALYZE`; without statistics, plans are not realistic.
4. **Tests** of the approved levels. Copy the assets to `tests/performance/`.
5. **Prove them.** In a copy inside a temporary folder, deleted at the end, remove an index or an eager load and confirm that a test fails.
6. Register the commands.

```toml
[tool.poe.tasks.test-performance-essential]
help = "Queries and rows read; every change, needs Docker"
cmd = "pytest tests/performance -m essential"

[tool.poe.tasks.test-performance]
help = "Cost and speed; stable machine"
cmd = "pytest tests/performance"

[tool.poe.tasks.test-performance-load]
help = "Load on a running application"
cmd = "locust -f tests/performance/locustfile.py --headless --reset-stats --only-summary --host ${LOAD_HOST:-http://127.0.0.1:8000}"
```

Declare the marker: `markers = ["essential: does not depend on the machine; every change"]`. Use the project's task runner (`just`, `make`, `nox`, `tox`, `hatch`, `poe`); none: `poethepoet`, which also works on Windows.

`test-all` includes only `test-performance-essential`.

## Minimum

Every numeric target has a test, and every operation under load has a target. Not lines.

Finish with: targets met / total, figures with their spread, environment and data volume, how each test was proved, and what these figures do not predict.
