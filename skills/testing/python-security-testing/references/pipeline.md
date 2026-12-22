# Pipeline

They are not tests of the application, so they run in their own jobs and do not enter `test-security`:

| Check | Tool | When |
| --- | --- | --- |
| Dangerous patterns | `ruff check --select S` (add `S` to the project's rules) | Every change |
| Known vulnerabilities in dependencies | `pip-audit` | When dependencies change, and every day |
| Secrets in the repository | `gitleaks`, or the platform's secret scanning | Every change |

- `pip-audit` sends names and versions of the dependencies to a public service. Private package names: ask first.
- A finding without a corrected version: record it with a reason and review date. Never ignore the whole tool.
- Ignoring a rule (`# noqa: S603`) needs a reason next to it.
- Actions pinned by commit, minimum permissions (`contents: read`), and no secrets in jobs started by forks.
- Dynamic scanners (OWASP ZAP) only against an own test environment, with the user's approval.
