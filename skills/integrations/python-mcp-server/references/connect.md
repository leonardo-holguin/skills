# Connect the server

## FastAPI

After adding every route, because the contract is read once:

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with mcp.session_manager.run():  # A mounted app does not run its own lifespan
        yield


app = FastAPI(title="Shop", version="1.2.0", lifespan=lifespan)
# ... routes ...
mcp = create_mcp(
    app,
    app.openapi(),
    Policy.load(settings.mcp_policy),
    environment=settings.environment,
    url=settings.mcp_url,  # https://api.example.com/mcp
    issuer=settings.token_issuer,
    verify=verify_token,
)
host = urlsplit(settings.mcp_url).netloc
app.mount(
    "/",  # Last: it receives every path that no route matched
    mcp.streamable_http_app(
        stateless_http=True,
        transport_security=TransportSecuritySettings(allowed_hosts=[host], allowed_origins=[]),
    ),
)
```

- An existing `lifespan`: put the `async with` inside it, around its `yield`.
- Mounted at `/`, the address is `/mcp` and the document that clients use to find the token issuer stays where they look for it, `/.well-known/oauth-protected-resource/mcp`. Mounted at `/mcp`, that document moves and discovery fails.
- Unknown paths of the API now answer the plain 404 of the mounted application. If the API has its own format for 404, add a last route that raises it for its prefix, such as `/api/{path:path}`.
- `environment` has no default that allows writing: missing, treat it as production.

## Names of the operations

The policy uses the `operationId`. FastAPI generates long names that include the path. For short names, `FastAPI(generate_unique_id_function=lambda route: route.name)`, with unique function names.

In an API that already has consumers this changes the names in their generated clients: ask, or use the current names in the policy.

## What the contract must say

The assistant knows only this. Complete it in the routes, not in the MCP server:

- Response model and description in each operation.
- Expected errors: `responses={404: {"model": Problem, "description": "Missing, or of another user"}}`. FastAPI does not discover them.
- Examples in the models: `Field(examples=["mug"])`.
- Tags: they decide what is hidden.

`changes`: pass the changelog of the API if the project keeps one. Do not write one by hand only for this.

## Tokens

`verify` is the function that the API already uses, and must check signature, expiry and **audience**: the address of the MCP server. Accepting tokens issued for other services lets them be reused here.

| The API uses | Do |
| --- | --- |
| Identity provider (OAuth 2.1 / OIDC) | Register the MCP server as a resource with scopes `mcp` and `mcp:write`. Clients sign in by themselves |
| Its own JWT | Issue a token for each person with that audience, those scopes and a short expiry |
| Cookies or server sessions | It needs tokens first. Do not send the cookie to the assistant |

**The token also works directly against the API.** The policy limits the tools, not the token: whoever has it can call any operation that the person can. So that a token to read cannot write, the API itself must refuse with 403 every method other than `GET` when the token has `mcp` without `mcp:write`. Add that check where the API identifies the person, and a test that calls the API without going through the MCP server. Where the policy does not allow writing, do not issue tokens with `mcp:write`.

The API and the server run in the same process and both accept that token. In a **separate service**, do not forward it: the API would receive a token issued for another. Exchange it for one of the API that keeps the person (OAuth token exchange), and replace the in-memory transport with a normal HTTP client with a timeout.

## Limits of the templates

- JSON bodies only: no files or forms. Header parameters are not accepted.
- A search with `POST` counts as `write`.
- Path values with slashes are refused, so `{path:path}` operations cannot be called.
- Other ASGI frameworks can pass their application and OpenAPI document, but only FastAPI was tested.
