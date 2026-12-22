---
name: python-tdd
description: Build Python features and fix bugs with test-driven development (red, green, refactor), one approved rule at a time, keeping the test fixed while the code is written. Covers new projects and legacy code without tests. Use when the user asks for TDD, test-first or red-green-refactor, when the project instructions say it uses TDD and code is about to be written, or when a bug should be reproduced with a failing test before fixing it.
license: MIT
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python TDD

Write one failing test for one agreed behavior, make it pass with the simplest code, clean up, repeat.

## When Not to Use

- Prototypes, one-off scripts and exploration: explore first, then discard it or add tests to what stays.
- Configuration, glue code, screens and layout.
- The user cannot say yet what the result should be: agree on that first.

## Rules

- No production code without a test that fails because that code is missing.
- One test at a time. Never write the whole suite first and then the whole implementation.
- The test must fail for the right reason: a wrong or missing result, not an import, syntax or fixture error.
- While making it pass, the test is frozen. If it looks wrong, stop, explain why with the rule, and ask the user.
- Never special-case the example of the test, catch the assertion or skip the test. Add another example to force the general solution.
- Expected values come from an approved rule or the user, never from the code.
- Test through the public interface. Tests that change with every refactor are testing the implementation.
- Refactor only on green, without changing behavior or tests in the same step.
- Every test has type hints and a one-line docstring that cites the rule and states the behavior.
- Follow the project's test folders and commands. None yet: `tests/unit/`, mirroring the package.

## Before the first test

1. List the behaviors as numbered rules with an example for each limit. Reuse the project's rules file (`docs/business-rules.md` or equivalent) if there is one.
2. Ask about anything that does not determine a result: limits, order, rounding, rejection. Wait for approval of the list.
3. Agree on the public interface: names, parameters, errors.
4. Order the rules: simplest useful case first, then limits, then rejections.
5. Run the existing suite. It must be green, or the failures known and reported.
6. Test runner missing or not runnable: stop, show the error and ask to install it or for the right environment. Never write a substitute for it, and never report tests as passing without running them. Without a real red there is no TDD.

## Cycle

For each rule:

1. **Red.** Write one test that cites the rule. Create only the signature needed to import it, raising `NotImplementedError`. Run it and show the failure.
2. **Green.** Write the least code that passes. Run the new test, then the suite of that type.
3. **Refactor.** Remove duplication and improve names, in code or in tests, never both at once. Run the suite.
4. Coverage of the lines and branches written in this cycle is 90% or more. Below it, there is code that no rule asked for: remove it, or agree on its rule. Never add a test only to raise the figure.
5. Mark the rule as done and continue. New cases that appear go to the list, not into the current cycle.

A new test that passes at once: check that the behavior was already covered by breaking the code briefly in a copy. If it was, keep the test only if it documents a different rule.

Report each cycle in one or two lines: rule, failure seen, change made. Commit only as the project or the user indicates; a good unit is one rule with its test and code.

## Critical rules: separate author

For money, permissions, legal limits or data loss, the test and the code should not have the same author:

1. Give a subagent with a clean context only the rule, the interface and the names of the existing fixtures.
2. It returns one test, and questions if the rule does not determine the result.
3. The main agent makes it pass without editing it.

No subagents: write the test before discussing any implementation, and ask the user to review the expected values. Do not use a subagent for every test; it is slow and rarely pays off.

## Projects

- **New project:** start with one thin behavior that crosses the application, then add rules inside it. Do not build layers in advance to satisfy tests.
- **Existing project:** apply TDD only to the code you touch; follow [references/legacy-code.md](references/legacy-code.md).

## Finish

State the rules covered, rules pending, and any test that was changed after it was written, with the reason.
