---
name: python-e2e-testing
description: Write and review a small set of end-to-end tests with pytest for the critical flows of a running Python application, through its HTTP API, a browser (Playwright) or the command line. Covers choosing flows, starting the application like production, test data, sessions, stable selectors, waits, evidence of failures and smoke checks after deployment. Use before answering any question about end-to-end tests, including slow or flaky suites, and when adding e2e, browser, Playwright, acceptance or smoke tests or checking a complete user flow.
license: MIT
compatibility: Browser tests need the Playwright browsers. Applications with a database or other services need Docker or a compatible engine.
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python End-to-End Testing

Check from outside, on the running application, that a user can complete the few tasks the business cannot lose.

## When Not to Use

- Business rules, limits and combinations: unit tests.
- Queries, constraints, message formats, API clients: integration tests.
- An application that cannot start with one command yet: solve that first.

## Choose the flows

1. List the tasks that stop the business or lose money or data when they fail: sign in, buy, pay, recover access, export.
2. Propose 3 to 10, each with an identifier, the steps in one sentence and the visible result (`FLOW-01`). Mark one to three as essential.
3. For each, answer: **which failure would only this test detect?** No answer, no test.
4. Wait for the user's approval of the list before writing. Never add flows on your own; suggest them at the end.

Per flow: the successful path, and one failure path only if the user must recover from it (declined payment).

## Rules

- Enter only through what users have: HTTP, browser, terminal. Never import application code, read its tables or call its internal functions.
- Same start command or image, migrations and database engine as production.
- Replace only third parties, with a local server. Everything else is real.
- Each test creates its own account and data through the public interface. No order between tests, no shared user, no seed.
- Check what the user sees: text, status, file, exit code. For a purchase, also that it can be found afterwards.
- No `sleep` in tests: wait for a visible condition with a limit.
- No automatic retries to hide failures. An unstable test is fixed or removed.
- Fake personal and payment data only. Traces, screenshots and logs can contain sessions: keep them private and with an expiry.
- Never against production, except approved read-only smoke checks.
- `pytest`, the browser or Docker missing: stop, show the error and ask. Never write a substitute, skip silently or report tests as passing without running them.
- Expected results come from the approved flow, not from what the application shows.
- Arrange, Act, Assert in blocks; type hints and a one-line docstring with the flow identifier. A flow with several steps is one Act.

## Set up

1. Ask how the application starts in production, which services and third parties it needs, and which entrances matter.
2. Copy one file to `tests/e2e/conftest.py` and adapt its constants:
   - [assets/conftest_image.py](assets/conftest_image.py) if there is a production image. Preferred.
   - [assets/conftest.py](assets/conftest.py) otherwise: starts a local process.
3. Remove the fixtures of entrances and services that are not used.
4. Install in the group of this test type: `pytest`, `httpx`, and as needed `pytest-playwright`, `testcontainers`, `pytest-httpserver`.
5. Register the marker `essential` and leave `tests/e2e` out of `testpaths`.

Details and variants: [references/environment.md](references/environment.md).

## Write

Load only the entrances in use:

- [references/api.md](references/api.md)
- [references/browser.md](references/browser.md)
- [references/cli.md](references/cli.md)

Independent author: this type suits an author who has not seen the code. If subagents are available, give one only the approved flows, the address of the running application or its public documentation, and the names of the fixtures.

## Run

```toml
[tool.poe.tasks.test-e2e-essential]
help = "Essential flows; on every change"
cmd = "pytest tests/e2e -m essential"

[tool.poe.tasks.test-e2e]
help = "All flows; before a release"
cmd = "pytest tests/e2e"
```

The project has both commands. Use its task runner (`just`, `make`, `nox`, `tox`, `hatch`, `poe`); none: `poethepoet`, which also works on Windows.

Pipelines, evidence, unstable tests and smoke checks: [references/ci.md](references/ci.md).

## Coverage

- Every approved flow has a passing test: 100%, not 90%. Report it as flows covered / flows approved.
- No minimum of lines. Reaching 90% through the whole application would need many slow tests for rules that other types already cover. Asked for it: explain this and offer to cover the gap with unit or integration tests.

## Workflow

1. Read the project's conventions and existing end-to-end tests; they win.
2. Agree on the flows.
3. Set up the environment and check that the application starts and answers.
4. Write one flow, run it alone, then the next.
5. Run the suite three times. Any difference is a defect.
6. Break each flow in a temporary copy (skip a save, remove the session cookie) and confirm that its test fails.
7. A failure: decide whether the application is wrong (report the bug), the test is wrong or the flow is unclear (ask). Never adjust the expected result to pass.

Finish with: flows covered, duration, what is replaced by a local server, bugs found and flows suggested but not written.
