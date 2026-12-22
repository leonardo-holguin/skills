# TDD in existing code

Never aim to cover the whole codebase. Protect what is about to change.

| Task | Order |
| --- | --- |
| New feature | Normal cycle in a new function or module, called from the old code by one line |
| Bug | Failing test that reproduces it, then the fix, then look for the same mistake nearby |
| Change in untested code | Characterization tests, then the test of the new behavior, then the change |
| Refactor | No red step: green before, the same tests green after |

## Bug

1. Confirm with the user or a rule what the correct result is. The reported behavior may be intended.
2. Reproduce it at the lowest level that shows it, with the reported data.
3. See it fail with the same wrong result the user reported. A different failure is a different bug.
4. Fix the cause. Keep the test and cite the ticket or the rule.

## Characterization tests

1. Call the code that will change with typical values and limits.
2. Record what it returns today, even if it looks wrong. Name them `test_current_behavior_...`.
3. List suspicious results for the user; do not fix them in this step.
4. The requested change breaks one of them: confirm that it is intended, then replace it with the test of the new rule.

## Code that cannot be tested

Make the smallest change that allows a test, with the user's approval, before the cycle:

| Obstacle | Minimal change |
| --- | --- |
| Logic mixed with I/O | Extract the calculation to a function that receives the data |
| Uses the current time or random values | Optional parameter with the current behavior as default |
| Creates its own client or connection | Receive it as a parameter, same default |
| Work done on import | Move it to a function |

- Use automated or mechanical edits: move, extract, add a parameter. No behavior changes.
- Extraction too risky: start with a slower test from outside (integration or end-to-end) and extract under its protection.
