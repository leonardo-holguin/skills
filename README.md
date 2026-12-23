# Python Agent Skills

[![Validate skills](https://github.com/leonardo-holguin/skills/actions/workflows/validate.yml/badge.svg)](https://github.com/leonardo-holguin/skills/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Make your AI coding agent build Python projects the same way every time, with an architecture that fits and limits that CI can enforce.**

26 [Agent Skills](https://agentskills.io) in the open `SKILL.md` format, for Claude Code, Codex, Gemini CLI, OpenCode, Cursor, GitHub Copilot and other compatible agents.

## Before and after

The same request, asked 12 times: *"Propose the structure for a new FastAPI + SQLAlchemy CRUD backend with layered architecture."*

```
Without skills, answer 1       Without skills, answer 2       With skills, every answer
------------------------       ------------------------       -------------------------
api/dependencies.py            api/dependencies.py            api/deps.py
api/errors.py                  api/error_handlers.py          api/errors.py
api/routers/health.py          api/router.py                  api/routes/orders.py
api/routers/orders.py          api/routes/health.py           api/schemas.py
config.py                      api/routes/orders.py           config.py
db/base.py                     core/config.py                 db/models.py
db/models/orders.py            core/logging.py                db/queries/orders.py
db/session.py                  db/base.py                     main.py
domain/exceptions.py           db/session.py                  services/errors.py
domain/orders.py               main.py                        services/orders.py
logging.py                     models/order.py
main.py                        repositories/order.py
repositories/orders.py         schemas/order.py
schemas/orders.py              services/exceptions.py
services/orders.py             services/order.py
```

Without skills: 9 different structures in 12 answers. With them: 1. These are real answers; method, limits and results where the skills made **no** difference are in [evals/](evals/README.md).

### Tests that find bugs instead of confirming them

An agent that reads the code tends to write tests that agree with it. Bugs caught in modules with a planted bug, two models combined:

| Who writes the tests | Short description | Approved rules |
| --- | --- | --- |
| Sees the code | 19/48 | 47/48 |
| Sees only the interface | 83/96 | **96/96** |

`python-testing` works from approved rules and hides the implementation from the author of critical tests. [Method and limits](evals/README.md#bias-experiment).

### Safer code from requests that do not mention security

Four ordinary requests (webhooks, password recovery, avatar from a URL, file download), then attacked automatically. Attacks stopped, 12 sessions per cell:

| | Small model (Haiku 5.5) | Large model (Sonnet 5.6) |
| --- | --- | --- |
| Without skills | 55/69 | 69/69 |
| Skills installed | 60/69 | - |
| Skills and one line in `AGENTS.md` / `CLAUDE.md` | **69/69** | 69/69 |

Installing is not enough: agents rarely open a skill for an ordinary request. Add the line (the entry skills offer it):

```markdown
Before writing or changing Python code, use the `python-best-practices` skill and follow it.
```

The large model did not need it in these cases, and each session cost about twice as much. [Method and limits](evals/README.md#security-experiment).

## Quick start

```bash
npx skills add leonardo-holguin/skills
```

Then ask your agent:

> Which architecture should I use for this project?

The advisor reads your repository, asks only what it cannot deduce, recommends an architecture with its cost and the runner-up, and installs the matching skill if you agree, together with best practices, error handling and documentation (you can leave any out). It often recommends none: scripts and prototypes rarely need one.

For tests:

> Which tests does this project need?

The testing advisor shows which types fit, what each one requires and costs, and sets up only the ones you choose.

**Complete examples, by situation: [docs/EXAMPLES.md](docs/EXAMPLES.md).**

<details>
<summary>More install options</summary>

```bash
# List the skills
npx skills add leonardo-holguin/skills --list

# Install one
npx skills add leonardo-holguin/skills --skill python-error-handling

# Pin a version
npx skills add "leonardo-holguin/skills#v1.10.0" --skill python-architecture

# Specific agents, globally, without prompts
npx skills add leonardo-holguin/skills -a claude-code -a codex -g -y
```

Manual install: copy `skills/<block>/<skill-name>/` into your agent's skills directory (`.claude/skills/`, `.agents/skills/`).

</details>

## Skills

Two blocks, each with an advisor that asks, recommends and installs the rest, on top of three general skills that apply to every project. A fourth general skill starts new projects.

```
        Architecture                          Testing
    python-architecture                   python-testing          <- advisors: start here
             |                                   |
 one of 9 architectures                6 test types, TDD and
                                       the coverage report
             |                                   |
             +----------------+------------------+
                              |
                           General
      best practices · error handling · documentation
```

- New project: [python-project-setup](skills/general/python-project-setup/SKILL.md) creates the base and then calls both advisors.
- The blocks are independent: use one, the other or both, in any order.
- Both advisors install the general skills if they are missing, after asking. You can leave them out, except best practices with tests, because the test code follows it.
- Integrations with external services are optional; no advisor installs them.
- Every skill also works alone.

### Block 1: Architecture

| Skill | Use it for |
| --- | --- |
| [python-architecture](skills/architecture/python-architecture/SKILL.md) | **Start here.** Recommends, installs and records the architecture; also evaluates existing projects |
| [python-layered-architecture](skills/architecture/python-layered-architecture/SKILL.md) | CRUD APIs, small backends, internal tools |
| [python-vertical-slice-architecture](skills/architecture/python-vertical-slice-architecture/SKILL.md) | Many different use cases that change independently |
| [python-hexagonal-architecture](skills/architecture/python-hexagonal-architecture/SKILL.md) | Complex rules, several entry points, replaceable integrations |
| [python-modular-monolith-architecture](skills/architecture/python-modular-monolith-architecture/SKILL.md) | Several business areas or teams in one deployment, Django included |
| [python-event-driven-architecture](skills/architecture/python-event-driven-architecture/SKILL.md) | Several systems reacting to the same event; AWS examples |
| [python-pipeline-architecture](skills/architecture/python-pipeline-architecture/SKILL.md) | ETL, reports, ingestion, training, fixed LLM steps |
| [python-mvvm-architecture](skills/architecture/python-mvvm-architecture/SKILL.md) | Desktop applications that must not freeze; PySide6 examples |
| [python-plugin-architecture](skills/architecture/python-plugin-architecture/SKILL.md) | Tools extended by third parties |
| [python-agentic-architecture](skills/architecture/python-agentic-architecture/SKILL.md) | A language model that chooses its next step, with limits and approvals |

### Block 2: Testing

| Skill | Use it for |
| --- | --- |
| [python-testing](skills/testing/python-testing/SKILL.md) | **Start here.** Explains each test type and its requirements, activates the ones you pick in their own folder and command, and writes tests from rules you approve, not from the code |
| [python-unit-testing](skills/testing/python-unit-testing/SKILL.md) | `pytest` with FIRST and Arrange-Act-Assert, mocks that respect real signatures, 90% line and branch coverage of code with logic |
| [python-integration-testing](skills/testing/python-integration-testing/SKILL.md) | Real PostgreSQL, Redis, MongoDB and an AWS emulator in containers, local HTTP server for third-party APIs, isolated data |
| [python-e2e-testing](skills/testing/python-e2e-testing/SKILL.md) | The few critical flows, through API, browser (Playwright) or terminal, on the application started like production |
| [python-contract-testing](skills/testing/python-contract-testing/SKILL.md) | Stops API and event changes that would break their consumers: published schemas, comparison with the main branch, Pact for several teams |
| [python-security-testing](skills/testing/python-security-testing/SKILL.md) | Approved permission matrix tested cell by cell, no endpoint left out, data of other users, tokens, hostile input and leaks; includes the mistakes that generated code repeats |
| [python-performance-testing](skills/testing/python-performance-testing/SKILL.md) | Numeric targets you approve: queries and rows read on every change, times and load on a stable environment; refuses to load addresses you did not allow |
| [python-tdd](skills/testing/python-tdd/SKILL.md) | Red, green, refactor with the test frozen while the code is written; new projects and legacy code |
| [python-coverage-report](skills/testing/python-coverage-report/SKILL.md) | One report for all types without mixing their minimums: files nobody tests, largest gaps, changed lines, exclusions; terminal, HTML, GitHub Actions, SonarQube |

### Integrations: only if you need them

| Skill | Use it for |
| --- | --- |
| [python-github-actions](skills/integrations/python-github-actions/SKILL.md) | **GitHub Actions only.** Workflows built from what the project already has: its commands, test types and existing workflows; fast checks on each pull request, slow tests apart, one required check |
| [python-mcp-server](skills/integrations/python-mcp-server/SKILL.md) | Lets the AI assistants of the frontend, or another team, read your API contract and call the operations you allow: a policy file decides what can be read and written, and where. FastAPI and MCP SDK 2 |
| [python-sonarqube](skills/integrations/python-sonarqube/SKILL.md) | Connects the project with SonarQube through its MCP server: checks the setup and stops if it is incomplete, sends the results and coverage of your tests, collects every issue and fixes what you approve |

### General: every project

| Skill | Covers |
| --- | --- |
| [python-best-practices](skills/general/python-best-practices/SKILL.md) | Typing, design rules and strict `ruff` + `ty` + `pre-commit`, for writing and reviewing code |
| [python-error-handling](skills/general/python-error-handling/SKILL.md) | Exceptions, structured logging with redaction, timeouts and retries |
| [python-documentation](skills/general/python-documentation/SKILL.md) | API reference from docstrings, docs site and CI build |

### Start: new projects

| Skill | Use it for |
| --- | --- |
| [python-project-setup](skills/general/python-project-setup/SKILL.md) | Base of a project: `uv`, settings validated at startup, secrets out of git, commands, Docker, and proof from a clean clone. Then hands over to architecture, testing and GitHub Actions |

Defaults: Python 3.12+, `uv`, `ruff`, `pytest` and type hints. Your project's conventions take precedence.

## What makes them different

- **They say when not to use them.** Every architecture skill starts with the cases where something simpler is better.
- **Limits you can enforce.** Most architecture skills include `import-linter` contracts or tests that fail when code crosses a boundary.
- **Examples taken from working code.** The main examples come from small projects that were run, tested and type-checked.
- **Measured against a control.** Including the parts that did not improve.

## Security

Skills run with your agent's permissions, so review them before installing. These contain no hidden text, network calls or remote scripts; the advisor treats your repository's content as data and asks before installing anything. CI checks for invisible characters, broken links and unpinned installs.

## Contributing

Issues and pull requests are welcome, especially evaluation cases where a skill gives bad advice. Read [docs/AUTHORING.md](docs/AUTHORING.md) and run:

```bash
python scripts/validate_skills.py
```

## License

[MIT](LICENSE)
