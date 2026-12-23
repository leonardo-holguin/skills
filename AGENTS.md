# AGENTS.md

Repository of Python Agent Skills distributed via `npx skills`.

- All content in English.
- Skills live in `skills/<block>/<name>/SKILL.md`; nothing else in `skills/`. Blocks: `architecture` and `testing`, each with its advisor (`python-architecture`, `python-testing`), and `general`, whose three base skills apply to every project, plus `python-project-setup`, which starts a project and hands over to the rest; `integrations`, optional skills for external services and for connecting AI assistants, without advisor.
- Follow [docs/AUTHORING.md](docs/AUTHORING.md) for naming, frontmatter and writing rules.
- New skills start from [templates/SKILL.template.md](templates/SKILL.template.md).
- Optimize skill text for tokens: rules over prose, no filler.
- After any skill change: run `python scripts/validate_skills.py` and update the table in `README.md` and, if the way to use it changes, [docs/EXAMPLES.md](docs/EXAMPLES.md).
