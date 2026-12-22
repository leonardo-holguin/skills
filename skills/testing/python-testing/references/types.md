# Test types

| Type | Folder | Catches | Requirements | Source of truth | Author sees the code? |
| --- | --- | --- | --- | --- | --- |
| Unit | `tests/unit` | Wrong business logic | Logic callable without I/O; approved rules; 90% coverage of code with logic | Business rules | No |
| Integration | `tests/integration` | Wrong queries, mappings, transactions, clients | The same engine as production, usually in a container; schema or migrations | Rules plus schema | Only schema and interface |
| End-to-end | `tests/e2e` | Broken main flows | Application that starts with one command; isolated environment; test data | Main user flows | No |
| Contract | `tests/contract` | Changes that break consumers | An API or events with real consumers; OpenAPI, JSON Schema or similar | The schema | No |
| Architecture | `tests/architecture` | Forbidden imports | Agreed limits between packages | The limits | Yes |
| Performance | `tests/performance` | Slower than agreed | Numeric targets; stable environment; realistic data volume | The targets | Yes |
| Security | `tests/security` | Missing permission checks, unsafe input | Roles and permissions listed; untrusted inputs identified | Permission matrix | No |

## Dedicated skills

Installed together with their type. A type without a row uses only this skill.

| Skill | Type |
| --- | --- |
| `python-unit-testing` | Unit |
| `python-integration-testing` | Integration |
| `python-e2e-testing` | End-to-end |
| `python-contract-testing` | Contract |
| `python-security-testing` | Security |
| `python-performance-testing` | Performance |

## Recommend

| Project | Start with | Add when |
| --- | --- | --- |
| Library, CLI, calculations | Unit | - |
| CRUD API or web | Integration | Unit, when rules appear; security, when there are roles |
| API with complex rules | Unit, integration | Contract, when another team consumes it |
| Workers, events | Unit, integration | Contract for published events |
| Data pipeline | Unit for steps, integration for loads | Performance, when there is a time window |
| Desktop | Unit for view models | End-to-end for one main flow |

Few end-to-end tests: one per critical flow. A rule that a unit test can check does not belong there.

## Tools

Use what the project already has. Otherwise:

| Type | Add |
| --- | --- |
| All | `pytest` |
| Unit | `pytest-cov`, `pytest-randomly`, `diff-cover`; `hypothesis`, only for rules that hold for every input |
| Integration | `testcontainers`; `pytest-httpserver` for third-party APIs |
| End-to-end | API: `httpx`; browser: `pytest-playwright`; services: `testcontainers`, `pytest-httpserver` |
| Contract | OpenAPI: `schemathesis`; events: `jsonschema`; comparison of versions: `oasdiff` |
| Architecture | `import-linter` |
| Performance | Queries and rows: `testcontainers`; function: `pytest-benchmark`; service: `locust` |
| Security | Nothing: permission tests use the test client. Dependency and static scans belong in CI, not in tests |

- Never replace the production database engine with SQLite in integration tests.
- Security tests cover the project's own application in a test environment, never third-party or production systems.

## Coverage

90% where lines mean something for the type. Measure each type alone: a joint figure hides gaps. `python-coverage-report` gathers them without mixing the minimums.

| Type | Minimum | Measured over |
| --- | --- | --- |
| Unit | 90% lines and branches | Code with logic |
| Integration | 90% lines and branches | Repositories, clients, queues, caches |
| Contract | 90% lines and branches | Routes, schemas, events |
| Security | Every cell of the permission matrix | Role × operation, allowed and denied |
| End-to-end | Every approved flow | Flows, not lines |
| Architecture | Every agreed limit | Packages, not lines |
| Performance | Every numeric target | Targets, not lines |

Every module belongs to at least one of the first three, except wiring. Report the ones that belong to none.

## Not types

Property-based tests, mutation testing, snapshots and TDD are techniques. They live inside the types above and have no folder.
