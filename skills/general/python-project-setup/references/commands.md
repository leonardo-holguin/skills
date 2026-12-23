# Commands

Use the task runner of the project. None: `uv add --dev poethepoet`.

```toml
[tool.poe.tasks]
dev = { cmd = "uvicorn --factory shop.main:create_app --reload", help = "Start the application" }
lint = { cmd = "ruff check", help = "Rules" }
format = { cmd = "ruff format", help = "Format the code" }
format-check = { cmd = "ruff format --check", help = "Format, without changes" }
types = { cmd = "ty check", help = "Types" }
```

- `test-<type>` commands are added by `python-testing`.
- Terminal tool: entry in `[project.scripts]` instead of `dev`.
- The README has them in the order in which a new person needs them: requirements, install, configure, start, check. Nothing else is needed to start.

```bash
uv sync
cp .env.example .env   # Fill in the empty values
uv run pre-commit install
uv run poe dev
uv run poe             # List the commands
```
