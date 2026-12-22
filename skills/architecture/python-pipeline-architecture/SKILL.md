---
name: python-pipeline-architecture
description: Pipeline (pipes and filters) architecture for Python - extract, transform and load steps with explicit data contracts, pure transformations, rejected-record handling, idempotent reruns, backfills and orchestration. Use when building or reviewing ETL/ELT jobs, batch processing, data ingestion, report generation, feature or training pipelines, document or LLM processing in fixed steps, or fixing pipelines that duplicate or lose data.
license: MIT
metadata:
  scope: architecture
  architecture: pipeline
  python: ">=3.12"
---

# Python Pipeline Architecture

Data flows one way through small steps, and running the same input twice leaves the same result.

## When Not to Use

Say so and propose the simpler option before applying it:

| Situation | Simpler option |
| --- | --- |
| Requests that need an immediate answer, CRUD | Layered application |
| One-off conversion | A script with functions |
| Transformation fully inside one database | SQL or dbt models |
| The next step is decided at run time by a user, a model or many states | Workflow or agent |
| Each event handled on its own in real time | Event consumer |

If the user still wants it, proceed.

## Structure

```
src/<package>/
├── records.py       # Data contracts between steps
├── extract.py       # Read from sources
├── transform.py     # Pure functions
├── load.py          # Write to targets
├── pipeline.py      # Connects steps, thresholds, run report
└── cli.py           # Parses arguments, opens connections
```

Several pipelines: one package each (`pipelines/sales/`), sharing only source and target clients.

## Rules

### Steps

- Steps do not import each other; only `pipeline.py` connects them.
- Transformations are pure: no I/O, clock or randomness. Dates and seeds are parameters.
- I/O only in extract and load.
- Exchange typed records or a DataFrame with a checked schema; never loose dicts.
- Split a step when it has another reason to fail or to be rerun, not for size alone.

### Data quality

- Validate at the entry, once. Later steps trust the contract.
- An invalid record is set aside with its location and reason, never dropped silently or fixed by guessing.
- Fail the run when rejects exceed a threshold or the input is empty: keep yesterday's data instead of publishing broken data.
- Report counts per run: read, accepted, rejected, written.

### Reruns

- Each run has an explicit scope (`day`, partition, file), passed as a parameter; never `today()` inside the code.
- Load replaces its scope in one transaction, or upserts by key. Never a plain append.
- Publish atomically: write to a temporary location, then swap.
- A backfill is the same code with other parameters.
- Details: [references/reliability.md](references/reliability.md).

### Volume

- Choose tools by size with [references/scaling.md](references/scaling.md). Start with one process.
- Stream with generators or chunks when the data may not fit in memory.

### Orchestration

- Business code does not import the orchestrator; tasks are thin calls to `pipeline.run(...)`.
- Cron or a scheduled job is enough for a few independent pipelines. Orchestrator (Airflow, Dagster, Prefect) when there are dependencies, backfills and several owners.

## Enforcement

`uv add --dev import-linter`, merge [assets/importlinter.toml](assets/importlinter.toml) into `pyproject.toml` and run `uv run lint-imports` in CI.

## Workflow

### New pipeline

1. Agree with the user: source, scope of a run, key of each record, target, tolerance to bad data, freshness.
2. Define `records.py`, then transformations with unit tests.
3. Add extract and load; follow [references/example.md](references/example.md).
4. Test the rerun, the empty input and the reject threshold.
5. Schedule it, with an alert on failure **and** on absence of a run.

### Review

Report with `file:line`, in this order: append without key or scope; silent drops; partial writes visible to readers; `now()` in logic; I/O in transformations; unbounded memory; missing run report.
