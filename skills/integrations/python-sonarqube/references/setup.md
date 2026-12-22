# Setup

Explain only the requirement that fails. The user writes the token; the agent never does.

## Server

- Own server: open its address, usually `http://localhost:9000`. In Docker, check `docker ps -a`: after closing Docker, the container may be stopped. Start it only with approval.
- Minimum version for the MCP server: Server 2025.1 or Community Build 25.1.

## Token

**My account → Security → Generate token**, type **User**. Project and global tokens do not work with the MCP server. Creating a project with the scanner also needs the "Create Projects" permission.

The user saves it outside the repository, as an environment variable: `SONARQUBE_TOKEN` for the MCP server, `SONAR_TOKEN` for the scanner.

## MCP server

Common form in agents that read JSON:

```json
{
  "mcpServers": {
    "sonarqube": {
      "command": "docker",
      "args": ["run", "--init", "-i", "--rm", "-e", "SONARQUBE_TOKEN", "-e", "SONARQUBE_URL", "-e", "SONARQUBE_READ_ONLY", "sonarsource/sonarqube-mcp"],
      "env": {
        "SONARQUBE_TOKEN": "${SONARQUBE_TOKEN}",
        "SONARQUBE_URL": "http://host.docker.internal:9000",
        "SONARQUBE_READ_ONLY": "true"
      }
    }
  }
}
```

- **`localhost` does not work**: inside the container it is the container itself. On the same machine use `host.docker.internal`; on Linux add `"--add-host", "host.docker.internal:host-gateway"` to `args`.
- SonarQube Cloud: `SONARQUBE_ORG` instead of `SONARQUBE_URL`. US and Australia also need the address.
- Read-only is enough for this skill.
- Not every agent replaces `${...}`: check it, and never save the file with the token in the repository.
- The server sends anonymous usage data; `TELEMETRY_DISABLED=true` turns it off.
- Other agents and the configuration generator: [official documentation](https://github.com/SonarSource/sonarqube-mcp-server).
- Restart the agent afterwards.

## Project

1. Copy [../assets/sonar-project.properties](../assets/sonar-project.properties) to the root and set the key, `sonar.sources` and `sonar.tests`.
2. Add `reports/` and `.scannerwork/` to `.gitignore`.
3. The project is created by the first analysis, or by hand in the interface with the same key.

## Command

```toml
[tool.poe.tasks.sonar-scan]
help = "Send the analysis to SonarQube; needs SONAR_TOKEN, SONAR_HOST_URL and Docker"
cmd = "docker run --rm -e SONAR_TOKEN -e SONAR_HOST_URL -v ${POE_ROOT}:/usr/src sonarsource/sonar-scanner-cli -Dsonar.qualitygate.wait=true"
```

- `SONAR_HOST_URL` follows the same rule: `http://host.docker.internal:9000`.
- `401`: wrong or expired token. `403`: it lacks permission to create or analyze.
- In CI: secrets of the platform, full history (`fetch-depth: 0`), and never in jobs started by forks.
