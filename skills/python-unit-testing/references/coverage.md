# Coverage in existing projects

Goal: 90%, without a rush of tests that only execute lines.

## Phases

1. Measure with [../assets/coverage.toml](../assets/coverage.toml) and tell the user the current figure and the largest gaps.
2. Set `fail_under` to the current value, rounded down. From here on it never goes down.
3. New and changed lines need 90% from the first day:

   ```bash
   pytest tests/unit --cov --cov-config=tests/unit/coverage.toml --cov-report=xml
   diff-cover coverage.xml --compare-branch=origin/main --fail-under=90
   ```

4. Raise `fail_under` whenever the suite exceeds it, in the same change.
5. At 90%, leave it fixed. Keep the check of changed lines.

- `diff-cover` measures lines, not branches; the total measures both.
- CI needs the full history to compare branches (`fetch-depth: 0` in GitHub Actions).

## What to cover first

1. Rules with money, permissions, legal limits or data loss.
2. Code that changes often or has had bugs.
3. The rest, when it is touched.

Old code without known rules: write characterization tests only before changing it, named `test_current_behavior_...`. They count for coverage but do not state that the behavior is correct.

## Reading the report

| Report shows | Usually means |
| --- | --- |
| Missing `except` block | Failure of a dependency not tested |
| `12->15` in Missing | One side of a condition never runs |
| Whole file at 0% | Not imported by any test, or it belongs in `omit` |
| 100% with few assertions | Lines run but nothing is checked |

Coverage finds code that no test runs. It does not show that the tests are good.

## Configuration

- The file lives in `tests/unit/` so that other test types keep their own figures. Pass `--cov-config` always.
- Do not put `--cov` in `addopts`: a single test would fail for not reaching 90%.
- `pytest-randomly` affects every suite in the environment. If another one depends on the order, disable it there with `-p no:randomly` and report it.
