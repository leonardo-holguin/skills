---
name: python-contract-testing
description: Protect the consumers of a Python REST API or of published events from breaking changes. Keeps the published OpenAPI and JSON Schema files in the repository, checks that the code follows them (Schemathesis, Pydantic), compares them with the main branch (oasdiff) and blocks incompatible changes until they are approved; Pact for several teams. Use before renaming, removing, retyping or making required any field, parameter, endpoint, status code or event that others consume, and when adding contract tests, versioning an API or event, or checking backward compatibility.
license: MIT
compatibility: The comparison needs oasdiff, or Docker to run it.
metadata:
  scope: agnostic
  python: ">=3.12"
---

# Python Contract Testing

Find out before publishing that a change breaks somebody who uses the API or the events.

## When Not to Use

- The API and its only client live in the same repository and are deployed together: end-to-end tests are enough.
- Business rules, permissions, queries: other types of test. A contract covers names, types, required fields and status codes.

## Compatible or not

| Change | API response, published event | API request, consumed event |
| --- | --- | --- |
| Add an optional field | Compatible | Compatible |
| Add a required field | Compatible | **Breaks** |
| Remove or rename a field | **Breaks** | Compatible if unknown fields are ignored; the data is lost |
| Change type, format or unit | **Breaks** | **Breaks** |
| Required becomes optional or null | **Breaks** | Compatible |
| Narrower limits | Compatible | **Breaks** |
| New value in an enumeration | Risk: old consumers may not know it | Compatible |

Same name and type with another meaning (cents to euros) breaks everything and no tool detects it: ask.

## Rules

- The published contract is a file in the repository: `contracts/openapi.json`, `contracts/events/<name>.v<N>.json`. It changes on purpose, never to make a test pass.
- **A request that implies an incompatible change: stop before editing.** Say who breaks and offer the compatible way. Continue only with the user's explicit approval.
- Compare with the main branch, not only with the file in the working tree: whoever breaks the API also updates the file.
- Incompatible change approved: publish the new version next to the old one, agree a withdrawal date, remove the old one when nobody uses it. Record the exception in `contracts/approved-breaks.txt` with the user's approval; never add lines on your own.
- Consumers ignore unknown fields. Never `extra="forbid"` in models that read messages or responses from others.
- Never edit an old example message: it represents data already sent.
- Replace the services behind the API with in-memory versions. Only shape is under test.
- `pytest`, `oasdiff` or Docker missing: stop, show the error and ask. Never write a substitute, skip silently or report tests as passing without running them.
- Arrange, Act, Assert in blocks; type hints and a one-line docstring in every test.

## Set up

1. Ask who consumes each API and event, whether they are deployed separately, and which ones are public. No separate consumers: say that this type is not needed.
2. Install in the group of this test type: `pytest`, `pytest-cov`, and as needed `schemathesis`, `jsonschema[format-nongpl]`.
3. Copy to `tests/contract/` and adapt imports and names:
   - [assets/export_contracts.py](assets/export_contracts.py): writes the current contracts.
   - [assets/test_published.py](assets/test_published.py): code and published files match.
   - [assets/check_breaking.py](assets/check_breaking.py): compares with the main branch.
   - [assets/coverage.toml](assets/coverage.toml): 90% of the API and event modules.
4. Show the user the first export for review, since it becomes a promise. Then commit it.

## Write

- API: [references/api.md](references/api.md)
- Events: [references/events.md](references/events.md)
- You consume the API of another team, or several teams with separate repositories: [references/consumers.md](references/consumers.md)

## Run

```toml
[tool.poe.tasks.test-contract]
help = "Contracts, and comparison with the main branch"
sequence = [
    { cmd = "pytest tests/contract --cov --cov-config=tests/contract/coverage.toml --cov-report=term-missing" },
    { cmd = "python tests/contract/check_breaking.py ${CONTRACT_BASE:-origin/main}" },
]
```

The project has the command `test-contract`. Use its task runner (`just`, `make`, `nox`, `tox`, `hatch`, `poe`); none: `poethepoet`, which also works on Windows. For a single test call `pytest` directly: the command fails below the minimum coverage.

Both steps block the pipeline on every change. The comparison needs the main branch: `fetch-depth: 0` in GitHub Actions.

Coverage: 90% of lines and branches of routes, schemas and events. Below it, an endpoint is usually hidden from the document or a documented answer never occurs. Do not add modules without contract to `source_pkgs`, nor remove one to reach the figure.

## Change a contract

1. Classify the change with the table above. Incompatible: rule of approval.
2. Change the code.
3. `python tests/contract/export_contracts.py` and review the difference of the files.
4. New event version: also add an example message.
5. Run `test-contract`.

Finish with: contracts covered, coverage reached, changes and their compatibility, consumers to notify and what is not checked.
