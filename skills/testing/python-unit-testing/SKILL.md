---
name: python-unit-testing
description: Write, review and measure Python unit tests with pytest. Applies FIRST and Arrange-Act-Assert, replaces APIs, databases, clocks and other external dependencies with autospecced mocks or in-memory fakes, and enforces 90% line and branch coverage of the code with logic. Use when writing or fixing unit tests, mocking a dependency, reviewing slow, flaky or fragile tests, or raising or enforcing unit test coverage.
license: MIT
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Unit Testing

Test one behavior at a time, in memory, with an expected value that comes from a rule and not from the code.

## When Not to Use

- SQL, ORM mappings, transactions, serialization over the network: a mock only confirms your assumptions. Use integration tests.
- Wiring, configuration, generated code and one-line delegation.

## FIRST

| Principle | Rule | Check |
| --- | --- | --- |
| **Fast** | No network, database, disk or `sleep`. Whole suite in seconds | `--durations=10`; investigate anything over 100 ms |
| **Isolated** | No order, shared mutable state or data from another test. Fixtures with function scope | `pytest-randomly` shuffles the order |
| **Repeatable** | Time, randomness, identifiers, time zone and environment are controlled | [assets/conftest.py](assets/conftest.py) blocks the network; run twice with different seeds |
| **Self-validating** | Precise assertions. No `print`, no manual review, no test without `assert` or `raises` | Breaking the rule turns the test red |
| **Timely** | Written with the code or before it, in the same change | Coverage of changed lines |

## Arrange, Act, Assert

```python
def test_paid_order_keeps_its_receipt(gateway: Mock) -> None:
    """BR-01: a paid order is charged once and keeps the receipt."""
    store = InMemoryOrderStore()

    pay("o1", 500, OPEN, gateway=gateway, store=store)

    assert store.receipts == {"o1": "receipt-1"}
    gateway.charge.assert_called_once_with("o1", 500)
```

- Three blocks separated by one blank line, in that order. Add `# Arrange`, `# Act`, `# Assert` only when a block needs inner blank lines.
- One action per test. Two actions are two tests.
- Several assertions are fine when they describe the same behavior.
- Expected exception: `with pytest.raises(SpecificError, match="...")` is Act and Assert together. Only the action goes inside.
- No `if`, `for`, `try` or calculations that repeat the code. Write expected values as literals.
- Long Arrange: use a fixture or a builder that shows only the data that matters.

## Tests

- Names state behavior: `test_<situation>_<result>`. One-line docstring with the rule, if the project numbers them. Type hints everywhere.
- Take expected values from approved rules, documentation or the user. Not determined by any of them: ask, do not copy what the code returns.
- Cover both sides of every limit, empty input, and each error the function promises.
- Same behavior with different data: `pytest.mark.parametrize`, with `ids` when the values do not explain themselves. Different behavior: another test.
- Test through the public interface; never private functions.
- Fixtures only for what several tests share. No `autouse`, except guards.
- `hypothesis` only for properties that hold for every input (round trips, totals that never go negative).

## External dependencies

| Dependency | Replace with |
| --- | --- |
| API, email, payments, queues | `create_autospec(Interface, instance=True, spec_set=True)` |
| Database behind a repository | In-memory fake when the test saves and reads; autospecced mock when only one answer matters |
| Clock, random, identifiers | Pass the value or a function as a parameter |
| Environment, settings | Pass a settings object; `monkeypatch.setenv` at the edge |
| Files | Pass the content; `tmp_path` if the path is the point |
| Own business logic, dataclasses | Nothing: use the real object |

- Every mock has a spec. Never a bare `Mock()` or `MagicMock()`.
- Replace the project's own interface, not the library: never mock `Session`, a cursor, `httpx` or `boto3` calls one by one.
- Prefer injecting the double over `patch`. If `patch` is needed: `autospec=True`, on the name where it is used.
- Assert calls only when the call is the result (charge, send, publish). Otherwise assert the returned value or the state.
- Test failures of the dependency too: `side_effect = TimeoutError`.

More cases, including code without an interface to replace: [references/test-doubles.md](references/test-doubles.md).

## Coverage: 90%

1. Install in the development group: `pytest`, `pytest-cov`, `pytest-randomly`, `diff-cover`.
2. Copy [assets/coverage.toml](assets/coverage.toml) and [assets/conftest.py](assets/conftest.py) to `tests/unit/` (or the project's unit test folder). Merge with an existing `conftest.py`.
3. Adjust `source` and `omit`. Run:

   ```bash
   pytest tests/unit --cov --cov-config=tests/unit/coverage.toml --cov-report=term-missing
   ```

4. Register it as a project command:

   ```toml
   [tool.poe.tasks.test-unit]
   help = "Unit tests with coverage"
   cmd = "pytest tests/unit --cov --cov-config=tests/unit/coverage.toml --cov-report=term-missing"
   ```

- The project has the command `test-unit`. Use its task runner (`just`, `make`, `nox`, `tox`, `hatch`, `poe`); none: `poethepoet`, which also works on Windows. For a single test call `pytest` directly: the command fails below the minimum coverage.
- 90% of lines **and branches**, only over code with logic.
- `omit` lists adapters, migrations and wiring, each with its reason. Never add a file with logic to reach the number; show every new entry to the user.
- `# pragma: no cover` needs a reason on the same line.
- Never write a test without a rule or a meaningful assertion to raise the figure. Uncovered line without a known rule: ask, or report it as dead code.
- Look at what the missing 10% is. An uncovered rule or error path is a gap even at 95%.
- Existing project below 90%: follow [references/coverage.md](references/coverage.md); the minimum rises in phases.

## Workflow

1. Read the project's test conventions; they win over this skill except for the rules on specs, expected values and coverage.
2. List the behaviors with their rules and limits. Ask about the ones without a clear result.
3. Logic mixed with I/O: propose the smallest extraction that allows a test, and wait for approval.
4. Write the tests, one behavior at a time.
5. Run them, then the suite with coverage, then linter and type checker. `pytest` missing or not runnable: stop, show the error and ask to install it or for the right environment. Never write a substitute for it, and never report tests as passing without running them.
6. A failing test: decide whether the code breaks the rule (report the bug), the test is wrong, or the rule is unclear (ask). Never adjust the expected value to pass.
7. For critical rules, break the code in a temporary copy and confirm that a test fails.

Finish with: behaviors covered, coverage reached, exclusions added, bugs found and open questions.

## Review

- [ ] Each test fails if its rule is broken
- [ ] One action, three blocks, literal expected values
- [ ] Every mock has a spec and replaces an external dependency
- [ ] Passes alone, in random order and without network
- [ ] No sleeps, real clock, real random values or leftover state
- [ ] 90% reached without filler tests or unjustified exclusions
