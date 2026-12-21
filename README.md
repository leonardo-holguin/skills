# Python Agent Skills

Python-focused [Agent Skills](https://agentskills.io) for AI coding agents. Installable with [`npx skills`](https://github.com/vercel-labs/skills) and usable by any agent that supports the open `SKILL.md` format: Claude Code, Codex (OpenAI), Gemini CLI, OpenCode, Cursor, GitHub Copilot and others.

## Install

```bash
# List available skills
npx skills add leonardo-holguin/skills --list

# Install all skills (interactive agent selection)
npx skills add leonardo-holguin/skills

# Install one skill
npx skills add leonardo-holguin/skills --skill python-<name>

# Install for specific agents, globally, without prompts
npx skills add leonardo-holguin/skills -a claude-code -a codex -a gemini-cli -a opencode -g -y
```

Manual install: copy `skills/<skill-name>/` into your agent's skills directory (e.g. `.claude/skills/`, `.agents/skills/`).

## Skills

| Skill | Scope | Description |
| --- | --- | --- |
| [python-best-practices](skills/python-best-practices/SKILL.md) | agnostic | SOLID, DRY, PEP 8/20/257, modern typing, Pythonic idioms, strict ruff + ty + pre-commit. For writing and reviewing code |
| [python-documentation](skills/python-documentation/SKILL.md) | agnostic | API reference from docstrings (Zensical + mkdocstrings), project/module Markdown only when needed, llms.txt, doctests, CI build |
| [python-error-handling](skills/python-error-handling/SKILL.md) | agnostic | Exception design and translation, boundaries, structured stdlib logging with context and redaction, timeouts, retries with tenacity |
| [python-agentic-architecture](skills/python-agentic-architecture/SKILL.md) | architecture: agentic | LLM agents: bounded loop, typed tools, approvals, prompt injection limits, evaluation; provider-neutral |
| [python-architecture](skills/python-architecture/SKILL.md) | agnostic | Architecture advisor: asks strategic questions, recommends an architecture from its catalog, installs its skill, records an ADR and scaffolds |
| [python-event-driven-architecture](skills/python-event-driven-architecture/SKILL.md) | architecture: event-driven | Event contracts, transactional outbox, idempotent consumers, DLQ, sagas; AWS examples (SNS, SQS, EventBridge, Lambda) and broker-neutral rules |
| [python-hexagonal-architecture](skills/python-hexagonal-architecture/SKILL.md) | architecture: hexagonal | Pure domain, use cases, `Protocol` ports, adapters, unit of work, import rules enforced in CI, tests per layer |
| [python-layered-architecture](skills/python-layered-architecture/SKILL.md) | architecture: layered | Presentation, service and data layers for CRUD backends, service-owned transactions, named queries, import rules enforced in CI, tests on a real database |
| [python-modular-monolith-architecture](skills/python-modular-monolith-architecture/SKILL.md) | architecture: modular-monolith | Business modules with public APIs, private internals, owned schemas, in-process events, boundaries enforced in CI, Django notes, service extraction |
| [python-mvvm-architecture](skills/python-mvvm-architecture/SKILL.md) | architecture: mvvm | Desktop GUIs: testable view models, thin views, background work without freezing; PySide6 examples |
| [python-pipeline-architecture](skills/python-pipeline-architecture/SKILL.md) | architecture: pipeline | Batch and data pipelines: record contracts, pure steps, rejected records, idempotent reruns, scaling, ML and LLM steps |
| [python-plugin-architecture](skills/python-plugin-architecture/SKILL.md) | architecture: plugin | Extensible tools: versioned contract, entry point discovery, isolation of failing plugins |
| [python-vertical-slice-architecture](skills/python-vertical-slice-architecture/SKILL.md) | architecture: vertical-slice | One self-contained module per use case, minimal sharing, independence enforced in CI |

**Scope:** `agnostic` works with any framework/architecture; otherwise the framework or architecture is named in the skill.

## Defaults

Unless a skill states otherwise, skills assume Python 3.12+, `uv`, `ruff`, `pytest` and type hints.

## Repository layout

```
skills/<skill-name>/SKILL.md   # One folder per skill (required file)
skills/<skill-name>/references/ # Optional on-demand docs
skills/<skill-name>/scripts/    # Optional executable helpers
skills/<skill-name>/assets/     # Optional templates/static files
templates/SKILL.template.md     # Starting point for new skills
docs/AUTHORING.md               # Naming and writing rules
scripts/validate_skills.py      # Spec validator (runs in CI)
```

## Contributing

Read [docs/AUTHORING.md](docs/AUTHORING.md), then run:

```bash
python scripts/validate_skills.py
```

## License

[MIT](LICENSE)
