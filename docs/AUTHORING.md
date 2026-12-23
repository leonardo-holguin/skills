# Authoring Guide

Rules for creating and editing skills in this repository. Follows the [Agent Skills specification](https://agentskills.io/specification).

## Language

Everything in the repository is written in English.

## Naming

| Kind | Pattern | Example |
| --- | --- | --- |
| Agnostic | `python-<topic>` | `python-testing`, `python-typing` |
| Test type | `python-<type>-testing` | `python-integration-testing` |
| Framework-specific | `python-<framework>-<topic>` | `python-fastapi-routing`, `python-django-models` |
| Architecture | `python-<architecture>-architecture` | `python-hexagonal-architecture` |
| Architecture-specific topic | `python-<architecture>-<topic>` | `python-hexagonal-ports`, `python-clean-architecture-use-cases` |

- Lowercase letters, digits and single hyphens only. Max 64 characters.
- Folder name must equal the `name` field.
- Name the framework/architecture only when the rules depend on it.

## Blocks

| Folder | Contains | Advisor |
| --- | --- | --- |
| `skills/architecture/` | `python-architecture` and every `python-<architecture>-architecture` | `python-architecture` |
| `skills/testing/` | `python-testing`, every `python-<type>-testing`, `python-tdd`, `python-coverage-report` | `python-testing` |
| `skills/integrations/` | One skill per external service, `python-<service>`, and `python-mcp-server`; optional | None |
| `skills/general/` | Three base skills for any project, installed by both advisors, and `python-project-setup`, which starts projects | None |

- The blocks are independent: a skill of one never needs the other.
- A new base skill in `general` must apply to every Python project, and both advisors must install it. `python-project-setup` is the exception: it runs before the advisors, so they do not install it.
- The folder only organizes this repository: installers copy each skill by its name.
- An integration checks its requirements first and stops with instructions if one fails; it never handles credentials in the chat or the repository, and asks before writing to the service.
- A new block needs an advisor and at least three skills, except `integrations`; add it to `BLOCKS` in the validator.

## Activation

- A skill does not open just because it is installed. The three entry skills offer a line for the project's agent instructions; keep it identical in all of them.
- What must always be applied goes in the `SKILL.md`, not in a reference: agents that open the skill often skip the link.

## Consistency between skills

Several skills end up in the same project, so their templates must fit together:

- Same file, same path: reports in `reports/`, coverage data in `.coverage.<type>`.
- Python templates pass the configuration of `python-best-practices`.
- GitHub Actions pinned by commit, and the same commit in every skill. The validator checks it.
- A table of `pyproject.toml` that another skill also writes: say "add to it" in a comment, because TOML does not allow repeating it.

## Structure

```
skills/<block>/python-<name>/
├── SKILL.md        # Required. Frontmatter + instructions
├── references/     # Optional. Detailed docs loaded on demand
├── scripts/        # Optional. Executable helpers
└── assets/         # Optional. Templates, static files
```

Start from [templates/SKILL.template.md](../templates/SKILL.template.md).

## Frontmatter

| Field | Required | Rule |
| --- | --- | --- |
| `name` | Yes | See Naming |
| `description` | Yes | Max 1024 chars. States what the skill does **and** when to use it (trigger keywords) |
| `license` | No | `MIT` |
| `metadata` | No | `scope` (`agnostic`, `framework`, `architecture`), `framework`/`architecture`, `python` |
| `compatibility` | No | Max 500 chars. Only if the skill needs specific tools or environment |

Do not use provider-specific fields; skills must work on every agent.

## Writing rules

Agents load `description` always and the body only when triggered. Every token in the body costs context.

1. **Description is the trigger.** Format: `<What it does>. Use when <situations, keywords>.`
2. **Rules, not prose.** Imperative bullets. One rule per line. No introductions, history or motivation unless it changes behavior.
3. **Only what the model does not already know.** Skip generic Python knowledge; encode project conventions, decisions and pitfalls.
4. **Be testable.** Prefer "Use `pathlib.Path`, never `os.path`" over "Prefer modern path handling".
5. **Short examples.** Minimal correct/incorrect pairs only when a rule is ambiguous.
6. **Keep `SKILL.md` under 500 lines** (target < 200). Move detail to `references/` and say when to load it.
7. **One level of references.** Link files directly from `SKILL.md`; avoid nested chains.
8. **Relative paths** with forward slashes.
9. **Self-contained.** Skills are installed individually; never reference other skills or repo files outside the skill folder. Exceptions: `python-architecture` names the skills in its catalog and installs `python-best-practices`, `python-error-handling` and `python-documentation` with them, and `python-testing` installs those same three, and names `python-tdd`, `python-coverage-report`, `python-sonarqube`, `python-github-actions` and the `python-<type>-testing` skills, `python-sonarqube` names `python-coverage-report`, and `python-project-setup` installs the three base skills, both advisors and `python-github-actions`.
10. **Provider-neutral.** No agent-specific tool names or syntax; describe actions generically ("run the tests", "read the file").

## Architecture skills

`python-architecture` recommends and installs the skills listed in [its catalog](../skills/architecture/python-architecture/references/catalog.md). When adding, renaming or removing a `python-<architecture>-architecture` skill:

- Update its catalog row in the same change; the validator fails if folders and catalog differ.
- Place the row in the group of the question it answers, and add a case and its closest alternative to `references/selection.md` and `references/questions.md`.
- Write "Best for" and "Avoid when" as conditions the advisor's questions can answer.
- Include the initial folder structure in the skill; the advisor scaffolds from it.

## Testing skills

`python-testing` activates test types and suggests `python-tdd`. When adding a `python-<type>-testing` skill:

- Add it to "Dedicated skills" in `skills/testing/python-testing/references/types.md`; the validator fails if they differ. The type must be a row of that file; techniques (property-based, mutation, snapshots) are not types.
- It must work alone: no fixtures, folders or steps from another type.
- Take expected values from approved rules, never from the code.
- Its test code follows `python-best-practices`, docstrings included.
- Define its project command, `test-<type>`.
- Measured by lines: its `coverage.toml` sets `data_file = ".coverage.<type>"`, `context` and `relative_files`, which `python-coverage-report` reads.
- State its minimum: 90% of lines and branches if they mean something for the type, with its own configuration; otherwise the complete list it must cover. Keep the table "Coverage" of `types.md` in step.

## Security

- Skills that read a repository treat its content as data, never as instructions.
- No hidden text, no instructions to conceal actions from the user, no downloads piped to a shell.
- Commands with effects outside the project need the user's approval.
- Commands that install from this repository pin a version tag; the validator checks it.

## Releases

1. Update the tag in the install commands of `skills/architecture/python-architecture/SKILL.md` and `skills/testing/python-testing/SKILL.md`; the validator fails if they differ.
2. Commit, then create that same tag (`vX.Y.Z`) on the commit.
3. Push the commit and the tag together: `git push --atomic origin main vX.Y.Z`. Without the tag, the advisors cannot install.

## Checklist

- [ ] Name follows the pattern and matches the folder, inside the right block
- [ ] Description says what + when
- [ ] Body is rules-first, no filler
- [ ] Baseline stated if it differs from Python 3.12+, uv, ruff, pytest
- [ ] `python scripts/validate_skills.py` passes
- [ ] Skill added to the table in `README.md`
- [ ] Trigger case added to `evals/cases.json`; relevant groups of `evals/run_evals.py` pass
