# Adapt the GitHub Actions templates

## Package manager

The templates use `uv` with one dependency group per type (`test-unit`...).

| Project | Install | Run |
| --- | --- | --- |
| `uv`, groups per type | `uv sync --locked --group test-<type>` | `uv run poe test-<type>` with `UV_NO_SYNC: "1"`; otherwise `uv run` removes the group just installed |
| `uv`, one group | `uv sync --locked` | Same |
| Poetry | `actions/setup-python`, `pipx install poetry`, `poetry install --with <group>` | `poetry run ...` |
| pip | `actions/setup-python` with `cache: pip`, `pip install -r requirements.txt` | The command |

- Lock file missing: propose creating it. Without it, CI changes from one day to the next.
- Never change the package manager to fit the template.

```yaml
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.13" # The version of production
          cache: pip
      - run: python -m pip install -r requirements.txt
```

## Python

- `.python-version` decides in `uv`. Missing: `uv` takes the Python of the runner, which changes without notice. Propose the version used in production.
- Applications: only that version. Libraries: minimum and latest version supported, in a matrix of the unit tests; the other types with one.

## Runners

- Linux includes Docker: Testcontainers works without `services:`.
- Windows and macOS only if the project is distributed there: they are slower, cost more in private repositories and do not run Linux containers by default.

## Private repositories

Each job consumes minutes, rounded up. Many jobs of seconds: join the fast types in one job with several steps, each with `if: ${{ !cancelled() }}`.

## Updates of actions

Pinned actions need somebody to update them:

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: monthly
```

Dependabot or Renovate already configured: add only this section.
