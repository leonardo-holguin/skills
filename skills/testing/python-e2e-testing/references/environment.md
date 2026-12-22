# Environment

| | Process (`conftest.py`) | Image (`conftest_image.py`) |
| --- | --- | --- |
| Use when | There is no image, or for fast local work | The image is what reaches production |
| Start | `MIGRATE` and `SERVE` commands | Same image for migrations and application |
| Application log | In the report of each failed test | `e2e-logs/app.log` at the end |

- `base_url` starts everything once per session. Playwright uses that same fixture for relative addresses.
- Readiness: poll an endpoint that checks the database, with a limit. Never a fixed wait.
- Build the image before the tests and pass its name in `E2E_IMAGE`: test the exact image that will be published.
- `host.docker.internal` is how the container reaches the test machine. The local server must listen on `0.0.0.0`, only during the tests; a strict firewall can block it.
- The project already has a Compose file that starts everything: use it, with a separate project name, database and ports.
- Workers and schedulers are part of the application: start them too, and wait for their visible effect.

## Third parties

- One local server (`pytest-httpserver`) for all of them; each test states the answers it needs.
- The application receives those addresses as settings. A fixed address in the code: propose making it a setting.
- Sign-in with an external provider: use a test provider or a test account approved by the user. Never disable authentication in the application for the tests.
- Email and SMS: capture them in a local service (Mailpit) and read the message from there.

## Data

- Unique values per test (`uuid4`), so that tests can run in any order and in parallel.
- No public way to create what a test needs (an administrator, an old order): use the project's own command or an administration API. Last resort: a fixture that inserts it, documented as an exception.
- No cleaning between tests: the database disappears with its container.
