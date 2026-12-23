# Writing the code

Mistakes that generated code repeats, because the feature works without the protection.

| Usual mistake | Do |
| --- | --- |
| Loads by identifier and returns it | Load with the owner in the same query: `where(id=..., owner_id=user.id)`. Put it in one dependency or repository method that every endpoint uses |
| Checks the role only in the interface, or in some endpoints | Default is denied: protect the whole router, and declare public operations explicitly |
| Uses `user_id` or `tenant_id` from the request | Take them from the verified session |
| Modifies first and checks later | Check, then act, in the same transaction |
| Saves the received body on the model (`**data`) | An input model per operation, only with editable fields and `extra="forbid"` |
| Returns the database object | An output model with the approved fields |
| `jwt.decode` without limits, or `verify_signature: False` | Fixed `algorithms`, `audience`, and `require` with `exp`; look up the user and check that it is active |
| Text joined into SQL, also in `ORDER BY` | Parameters; column names from a fixed list |
| `if ".." in name` | `path = (root / name).resolve()` and `path.is_relative_to(root)` |
| `subprocess(..., shell=True)` | List of arguments, `--` before values from users |
| Requests any URL received | List of allowed hosts. If it must be open: only `https`, every resolved address `is_global`, no redirects, short time limit, and connect to the address that was checked, since the name can change between both steps |
| `pickle`, `yaml.load`, `eval` on received data | `json`, `yaml.safe_load`, a parser |
| Recovery token that still works after asking for another one | A new token cancels the previous ones; one use, expiry, stored hashed; changing the password closes the sessions |
| `random` for tokens; `==` for secrets | `secrets.token_urlsafe()`; `hmac.compare_digest()` |
| Fast hash for passwords (`sha256`) | Argon2, scrypt or bcrypt through a maintained library |
| Default secret in the code (`os.getenv("KEY", "secret")`) | Required setting: without it, the application does not start |
| `except` that continues when the check fails | A failed or unavailable check means denied |
| `allow_origins=["*"]` with credentials, `verify=False`, debug mode | Explicit origins, certificates always verified, debug mode only locally |
| Logs the request or the exception with its data | Log identifiers; never tokens, passwords or bodies |

- Never invent cryptography, sessions or password storage: use the framework or a maintained library.
- A package suggested from memory may not exist or may be an imitation: check its name and page before installing it.
- Correcting a hole: test first, then the smallest change, then look for the same mistake in the other operations.
