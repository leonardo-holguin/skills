# Examples

How to use the skills: what to ask, which skill answers, what it asks you and what you get.

## How it works

1. **Install** the entry skill of your situation. It offers the others when they are needed.
2. **Ask in your own words**, in any language. The agent opens the skill that matches.
3. **Answer and approve.** The skills propose first; they write, install or send something only after you agree.

The agent does not open the skill you expected? Name it: *"Use the python-testing skill to..."*. Just installed? Start a new session if the agent does not see it.

## Where to start

| Your situation | Say | Skill |
| --- | --- | --- |
| New project | "Create a new Python project for an API from scratch" | `python-project-setup` |
| It does not start on another machine | "The app works on my machine but a colleague cannot install it" | `python-project-setup` |
| Doubts about the structure | "Which architecture should I use for this project?" | `python-architecture` |
| No tests, or a type is missing | "Which tests does this project need?" | `python-testing` |
| Feature or bug, test first | "Fix this bug with TDD" | `python-tdd` |
| Something is slow | "The orders list got slow" | `python-performance-testing` |
| Fear of data leaks between users | "Check that a customer cannot read the invoices of another" | `python-security-testing` |
| Tests on each pull request | "Run our tests on every pull request in GitHub" | `python-github-actions` |
| Frontend uses AI against your API | "Add an MCP server so the frontend team can use AI with our API" | `python-mcp-server` |
| SonarQube issues | "Check what SonarQube says and fix the important issues" | `python-sonarqube` |
| Coverage of everything | "Show me the coverage of all the test types" | `python-coverage-report` |
| Errors and logs | "Review how this service handles errors" | `python-error-handling` |
| Review of code | "Review the code in src/shop/prices.py" | `python-best-practices` |
| Documentation site | "Create the documentation of this library" | `python-documentation` |

## Example 1: a new API, from nothing to tested

```bash
mkdir bookings && cd bookings
npx skills add "leonardo-holguin/skills#v1.11.0" --project --skill python-project-setup
```

> Create a new Python project for a small bookings API.

1. **It asks** the type of project, Python version, Docker and where it will be hosted.
2. **It proposes** the files, the commands and the skills to install. You can leave any out.
3. **Base:** `uv`, lock file, validated settings, `.env.example`, commands.
4. **Architecture:** `python-architecture` asks about rules, integrations and team; for a simple CRUD it usually recommends layers.
5. **Tests:** `python-testing` shows the types and asks you to approve the rules, for example:

   > BR-01: a booking lasts between 1 and 14 nights, both included.

6. **Proof:** it clones the project in a temporary folder and follows only the README.

You give much better answers with all the data in the first message:

> Create a new Python project here for a small bookings API. FastAPI, Python 3.13, Docker, not on GitHub, one developer, simple CRUD. Settings: DATABASE_URL (secret) and ENVIRONMENT. Only unit tests. Rule: a booking lasts between 1 and 14 nights, both included.

## Example 2: tests for a project that has none

```bash
npx skills add "leonardo-holguin/skills#v1.11.0" --project --skill python-testing
```

> This project has no tests. Which ones does it need?

1. **It shows** every type with what it catches, what it needs and whether it applies.
2. **You choose**, for example unit and integration. Integration needs Docker.
3. **It writes the rules** it understood and asks about what is not clear: *"Is day 30 still a full refund?"* This is the most valuable step: read it calmly.
4. **It creates** `tests/unit/` and `tests/integration/`, each with its command and its 90% minimum.
5. **It reports the bugs** that the tests find, and waits before correcting them.

Later: *"Add security tests"*. It activates the new type without touching the others.

```bash
uv run poe test-unit
uv run poe test-integration
uv run poe coverage-report
```

## Example 3: an existing project with doubts about its structure

> Evaluate the architecture of this project. Should we split it into microservices?

It reads the code, asks only what it cannot deduce, and answers with a recommendation, its cost, the runner-up and what would change its mind. "Keep what you have" is a frequent answer. If you migrate, it does so in phases and records the decision in `docs/adr/`.

## Example 4: from local tests to a protected main branch

> Run our tests automatically on every pull request in GitHub.

`python-github-actions` reads your commands, test types and workflows, and proposes the jobs: fast ones on each pull request, slow ones weekly. After pushing, you require one check in the branch rules: `ci-ok`.

GitHub Actions only. With another platform it stops and says so.

## Example 5: SonarQube

> Check what SonarQube says about this project and fix the important issues.

It needs the SonarQube MCP server, `sonar-project.properties` and an analysis with code. If something is missing it explains how to solve it and stops, because an empty project also shows "0 issues". With everything in place it collects the issues, orders them by risk, proposes a plan and corrects what you approve.

Never paste the token in the chat: save it in an environment variable.

## Example 6: the frontend team works with AI against your backend

> Add an MCP server so the frontend team can use their AI assistants with our API.

`python-mcp-server` lists your operations and asks what can be read, what can be written, where, and what must stay hidden. Your answers go to `mcp_policy.toml`, which you review like code. The assistant reads the generated contract and calls the API with the permissions of each person; in production it does not write unless you decide it.

Before that, `python-contract-testing` keeps the contract correct: the assistant knows only what it says.

## Example 7: day to day

| You say | What happens |
| --- | --- |
| "Add a cancellation endpoint" | It follows the installed architecture: each piece goes to its layer |
| "Use TDD: cancelling is free up to 48 hours before" | One failing test, the minimum code, cleanup |
| "Review this pull request" | Findings by severity, with file, line and correction |
| "Rename `total_cents` to `amount_cents` in the API" | With `python-contract-testing`, it warns which consumers break before editing |

## Skills that work together

| Goal | Skills, in order |
| --- | --- |
| New service | `python-project-setup` → `python-architecture` → `python-testing` → `python-github-actions` |
| API for a frontend that uses AI | `python-architecture` → `python-contract-testing` → `python-security-testing` → `python-mcp-server` |
| Rescue an old project | `python-testing` (record how it behaves today) → `python-architecture` → changes in phases |
| Prepare a release | `python-security-testing` → `python-e2e-testing` → `python-performance-testing` |
| Quality visible to the team | `python-coverage-report` → `python-sonarqube` → `python-github-actions` |

## Advice

- **Do not install all of them.** Start with one entry skill; it brings the ones that apply.
- **One architecture per project**, and at most one complementary one.
- **Add the activation line** to `AGENTS.md` or `CLAUDE.md`; without it, agents often write code without opening the skills: *"Before writing or changing Python code, use the `python-best-practices` skill and follow it."*
- **Answer the questions about limits** ("both included?"). In our measurements, approved rules made more difference than anything else.
- **Your conventions win.** Write them in `AGENTS.md` or `CLAUDE.md` and the skills follow them.
- **Pin the version** (`#v1.10.0`) so that the whole team has the same rules.
- Green tests, a green quality gate or 90% coverage do not prove that the software is correct or secure. The skills say what was left unchecked: read that part.
