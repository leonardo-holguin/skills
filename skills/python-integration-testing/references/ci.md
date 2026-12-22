# CI, speed and stability

## Pipeline

- Run in its own job, apart from unit tests: with the coverage command of the skill.
- The runner needs a container engine. GitHub-hosted Linux runners have one; Windows and macOS runners do not run Linux containers by default.
- Pull requests from forks need no secrets, because every service is local.
- Testcontainers removes containers at the end, even after a crash, through its `ryuk` helper. Disable it only where privileged containers are forbidden, and clean up in the pipeline.

## Slow suite

1. `--durations=10` to find out whether the time is in start-up or in tests.
2. Containers started more than once: a fixture lacks `scope="session"`.
3. Many tests with `committed_engine`: move to `session` the ones that do not need real commits.
4. Tests that check business rules: move them to unit tests.
5. Only then, `pytest-xdist`.

## Unstable test

| Symptom | Usual cause |
| --- | --- |
| Fails only with the whole suite | Data left by another test, or a session opened outside the fixture |
| Fails only in CI | Time zone, order without `ORDER BY`, slower machine with a short limit |
| Fails sometimes | `sleep`, message not received yet, real concurrency bug |
| Hangs | Lock held by an open transaction; add a time limit and find it |

Never fix it with automatic retries: find the cause, because it may be a bug in the code.
