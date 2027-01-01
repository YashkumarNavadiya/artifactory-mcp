# artifactory-mcp

[![Artifactory MCP server](https://mcprush.com/badge/yashkumarnavadiya-artifactory-mcp/card.svg)](https://mcprush.com/to/yashkumarnavadiya-artifactory-mcp?ref=badge)

[![CI](https://github.com/YashkumarNavadiya/artifactory-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/YashkumarNavadiya/artifactory-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Token-efficient, zero-dependency **MCP server for JFrog Artifactory** — list repositories, inspect storage and builds, and run AQL / GAVC / property searches over the Artifactory REST API.

## Installation
```json
{
  "mcpServers": {
    "artifactory": {
      "command": "uvx",
      "args": ["artifactory-mcp"],
      "env": {
        "ARTIFACTORY_URL": "https://your-company.jfrog.io/artifactory",
        "ARTIFACTORY_TOKEN": "your-access-token"
      }
    }
  }
}
```

## License
MIT — see [LICENSE](LICENSE).

---

*Independent community MCP server; not affiliated with JFrog Ltd.*

<!-- mcp-name: io.github.YashkumarNavadiya/artifactory-mcp -->

## Enterprise SSO (OAuth 2.1 + PKCE) — Optional

Static API key / token auth remains the **default** — if you already set your standard API token env var, no OAuth setup is required.

For enterprise SSO (Okta, Microsoft Entra ID, Google Workspace, Ping, or native OIDC), configure:

```bash
export ARTIFACTORY_OAUTH_CLIENT_ID="your-public-client-id"
export ARTIFACTORY_OAUTH_AUTH_URL="https://sso.example.com/oauth2/authorize"
export ARTIFACTORY_OAUTH_TOKEN_URL="https://sso.example.com/oauth2/token"
export ARTIFACTORY_OAUTH_SCOPE="openid profile email"  # optional
```

Then run the `artifactory_oauth` tool with `{"action": "login"}` to complete browser PKCE login (tokens are stored locally with `0600` permissions and auto-refreshed), or pass a gateway-issued token directly via `ARTIFACTORY_OAUTH_TOKEN`.
