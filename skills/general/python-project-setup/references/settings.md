# Settings

Template: [../assets/config.py](../assets/config.py), with `uv add pydantic-settings`. Change the `SHOP_` prefix and the fields.

| Option | Without it |
| --- | --- |
| `hide_input_in_errors=True` | **One missing setting prints the value of all the others**, passwords included, in the startup log |
| `env_ignore_empty=True` | `DATABASE_URL=`, copied from `.env.example`, passes as a valid empty secret |
| `extra="ignore"` | A variable of another tool in `.env` stops the application |
| `SecretStr` | The value appears when printing the settings |

- Create `Settings()` once, in the entry point, and pass values from there. Never at import time: it breaks tests and tools that only import the module.
- `os.environ` and `os.getenv`: only in the settings module.
- No default for what must be decided in each environment (addresses, secrets, environment name). Default only for what is safe anywhere.
- `extra="ignore"` also hides a misspelled optional name. That is why what matters is required.
- `.env` is only for development. Production uses the variables or secret store of its platform.
- Functions without an entry point (AWS Lambda): create `Settings()` inside the cached function that opens the connections, instead of reading `os.environ` there.
- Libraries have no settings: they receive arguments.
- Another settings library in use (`environ`, `dynaconf`, Django settings): keep it and apply the same rules.

## `.env.example`

Every variable, without real values, with where to get each secret. Optional ones, commented with their default.

```bash
SHOP_ENVIRONMENT=development
# Ask the team for it
SHOP_DATABASE_URL=
# SHOP_PORT=8000
```

## Tests of the settings

In a temporary folder, so that they do not read the `.env` of the machine (`monkeypatch.chdir(tmp_path)`):

1. A required setting is missing: the error names it and does not contain the value of another one.
2. An empty secret counts as missing.
