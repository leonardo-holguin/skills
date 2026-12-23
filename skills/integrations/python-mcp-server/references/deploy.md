# Deploy and connect clients

## Problems and causes

| Symptom | Cause |
| --- | --- |
| 421 in every request | The public host is not in `allowed_hosts`. By default only localhost works. The reason is only in the server log |
| 403 "Invalid Origin" | A client in the browser: add its exact origin to `allowed_origins` |
| 403 with a valid token | It lacks the scope `mcp` |
| 401 with a token that the API accepts | Its audience is not the address of the MCP server |
| 500 "Task group is not initialized" | The lifespan does not run `mcp.session_manager.run()` |
| 404 "Session not found", sometimes | Older clients with several workers: `stateless_http=True` |
| Redirect refused, to `http://` | Behind a TLS proxy: `uvicorn --proxy-headers --forwarded-allow-ips=<proxy>` |
| A created resource answers 404 in the next call | Not the MCP server: the API keeps state in the memory of one worker |
| The server does not start and names an operation | The policy and the contract differ: an operation was renamed, removed or hidden |

## Before opening it

- HTTPS, and the same request limit per person as the API. A loop of an assistant makes many calls.
- Staging with synthetic data. If reads are allowed in production, only operations without personal data of third parties.
- An alert or a panel for calls with status 403, 404 and 5xx: they show both problems of the contract and abuse.
- Turn off quickly: a setting that does not mount the server.

## Changing the policy

A pull request that changes `mcp_policy.toml`, approved by the backend team: add the file to `CODEOWNERS` or its equivalent. The server reads it at startup.

Breaking changes of the contract also break what assistants generate. Compare the contract with the published one in CI.

## For the other team

Give them: the address, transport "Streamable HTTP", how to get the token, and what each environment allows. Many clients read a file such as:

```json
{
  "mcpServers": {
    "shop-api": {
      "type": "http",
      "url": "https://staging.example.com/mcp",
      "headers": { "Authorization": "Bearer ${SHOP_MCP_TOKEN}" }
    }
  }
}
```

- The format changes between clients: check the documentation of theirs. With an identity provider, leave out `headers`: the client opens the sign-in.
- The token goes in an environment variable, one per person. Never in the repository.
- Suggest a line for the agent instructions of their project: "Before writing code that uses the API, search and describe the operation with the `shop-api` MCP server. Do not guess fields."
