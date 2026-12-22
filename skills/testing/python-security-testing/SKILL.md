---
name: python-security-testing
description: Test that each user of a Python application can only do and see what is allowed, and write the code that passes. An approved permission matrix with a test per cell, a check that no endpoint is left out of it, access to data of other users (IDOR), sessions and tokens, protected fields, hostile input (SQL injection, file paths, internal URLs) and leaks in answers and logs. Use when testing or reviewing permissions, roles, authentication, JWT, multi-tenant isolation or untrusted input, when asking whether an API or endpoint is secure, or before publishing an application with users.
license: MIT
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Security Testing

Prove what the application refuses, not only what it allows.

## Rules

- **The permission matrix decides**, and the user approves it. Never deduce it from the code: a missing check would become the expected result. Propose it from the purpose of each operation and mark every doubt.
- Test only this application, on a local or test environment, with invented users and data. Never production, third-party systems or real credentials.
- Never disable or replace authentication here. Tests sign in with the real mechanism, using test keys and users.
- Every rejection also checks that **nothing changed**: data, messages sent, outgoing requests.
- Rejected requests are otherwise valid. A 422 for a bad body hides that the permission is missing.
- Assert the exact status. `!= 200` also accepts a crash.
- A test that finds a hole: stop, report operation, actor, effect and severity, and wait for approval before changing the code. Never write the hole in a public issue or commit message.
- Never weaken a check, a matrix cell or a test to make the suite pass.
- Real secret found in the repository: report where it is without copying its value; it must be revoked, not only deleted.
- Green tests do not mean "secure". Say what was not checked; money, health or personal data at scale need a professional review.
- `pytest` missing or not runnable: stop, show the error and ask. Never write a substitute or report tests as passing without running them.
- Arrange, Act, Assert in blocks; type hints and a one-line docstring in every test.

## Workflow

1. **Inventory.** List operations (hidden and administrative ones too), actors, resources with an owner or tenant, sign-in mechanism, and where text from outside reaches SQL, files, commands, templates or URLs.
2. **Matrix.** Fill [assets/permissions.toml](assets/permissions.toml): every operation, every actor. Always include `anonymous` and `other`, a user with the same role who does not own the resource. No approved matrix in the project: **your turn ends here.** Write no file and no test yet, even if the request was to test everything. Answer with:
   - The proposed matrix as a table, with the doubtful cells marked and one question for each doubt.
   - Holes already visible in the code, by severity, without correcting them.
   - The areas of step 4 that you will test after the approval.
3. **Matrix tests.** Only with an approved matrix: write it to `tests/security/permissions.toml` and adapt [assets/test_permissions.py](assets/test_permissions.py). It covers each cell and fails if an operation is missing from the matrix.
4. **The areas that exist here**, and only those:

   | Area | When | Read |
   | --- | --- | --- |
   | Access and sessions | Always with users | [references/access.md](references/access.md) |
   | Input and leaks | Text from users reaches SQL, files, URLs or models; always leaks | [references/input.md](references/input.md) |

5. **Prove the tests.** In a copy inside a temporary folder, deleted at the end, remove each protection (owner check, role, signature, path check) and confirm that a test fails. A test that never fails protects nothing.
6. Register the command and run it on every change.

Writing or correcting the application's code: read [references/secure-code.md](references/secure-code.md) first. Dependencies, static analysis and secrets go in the pipeline: [references/pipeline.md](references/pipeline.md).

```toml
[tool.poe.tasks.test-security]
help = "Permissions, sessions, hostile input and leaks"
cmd = "pytest tests/security"
```

The project has the command `test-security`. Use its task runner (`just`, `make`, `nox`, `tox`, `hatch`, `poe`); none: `poethepoet`, which also works on Windows.

## Answers

| Situation | Answer |
| --- | --- |
| No session, or an invalid one | 401 |
| Signed in, role never allowed | 403 |
| Resource of another user or tenant | 404, identical to one that does not exist |

The project already uses 403 for the third case: keep it if the user accepts that identifiers can be discovered.

## Minimum

100% of the cells and 100% of the operations in the matrix, not lines. Database: the real engine in a container if permissions are filtered in queries or by the database itself; otherwise in memory.

Finish with: cells tested / total, areas covered, holes found by severity, protections removed to prove the tests, and what is not checked.
