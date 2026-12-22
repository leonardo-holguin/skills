# CI and stability

| When | What |
| --- | --- |
| Every change | `-m essential` |
| Before a release | All flows, on the image to be published |
| After deployment | Smoke checks |

- Install the browser with its system libraries: `playwright install --with-deps chromium`.
- Options for evidence: `--screenshot only-on-failure --tracing retain-on-failure --output test-results`.
- Upload `test-results/` and `e2e-logs/` only on failure, with a short expiry. Add both to `.gitignore`. Playwright empties its output folder at the start.
- Open a trace with `playwright show-trace trace.zip`.

## Unstable test

1. Repeat it alone, twenty times, then with the suite.
2. Read the trace and the application log of a failed run.
3. Find the cause:

| Symptom | Usual cause |
| --- | --- |
| Element not found, sometimes | Assertion without waiting, or an animation |
| Fails only with others | Shared account or data |
| Fails only in CI | Slower machine, time zone, language of the browser |
| Click without effect | The page was not ready: a real defect that users also suffer |

4. Not solved today: move it out of the blocking job, with a task and an owner. Never leave it with retries.

## Slow suite

Remove flows already covered below, obtain sessions through the API, then run in parallel with `pytest-xdist`. Each worker starts its own application and database: check memory first.

## Smoke checks after deployment

- Separate folder or marker and separate configuration, with the address as a parameter.
- Read only: version, health, main page, a public search. No purchases, messages or accounts without the user's explicit approval.
- Under a minute. A failure means reviewing or reverting the deployment.
