# artifactory-mcp

[![Artifactory MCP server](https://mcprush.com/badge/yashkumarnavadiya-artifactory-mcp/card.svg)](https://mcprush.com/to/yashkumarnavadiya-artifactory-mcp?ref=badge)

[![PyPI](https://img.shields.io/pypi/v/artifactory-mcp.svg)](https://pypi.org/project/artifactory-mcp/) [![CI](https://github.com/YashkumarNavadiya/artifactory-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/YashkumarNavadiya/artifactory-mcp/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![MCP Registry](https://img.shields.io/badge/MCP_Registry-Published-38bdf8.svg)](https://registry.modelcontextprotocol.io/)

Token-efficient, zero-dependency Model Context Protocol (MCP) server for JFrog Artifactory REST API & AQL search

## Highlights

- **Zero runtime dependencies** — pure Python standard library (`urllib`, `json`, `subprocess`, `ssl`), minimal supply-chain footprint.
- **Token-efficient output** — compact structured JSON responses designed to conserve LLM context.
- **Dual transport** — `stdio` (default for desktop clients) and `--http` (Streamable HTTP on `127.0.0.1:8000/mcp`).
- **Token-first + optional Enterprise SSO** — works immediately with static API tokens, with optional OAuth 2.1 + PKCE (`0600` local token cache).

## Quickstart & Client Configuration

### Claude Desktop / Cursor / VS Code (`uvx`)

```json
{
  "mcpServers": {
    "artifactory": {
      "command": "uvx",
      "args": [
        "artifactory-mcp"
      ],
      "env": {
        "ARTIFACTORY_TOKEN": "your-artifactory-token",
        "ARTIFACTORY_URL": "your-artifactory-url"
      }
    }
  }
}
```

### CLI Usage (`pip` / `pipx`)

```bash
pip install artifactory-mcp
artifactory-mcp           # stdio (default)
artifactory-mcp --http    # Streamable HTTP on 127.0.0.1:8000/mcp
```

## Tools (5)

| Tool | Description | Parameters |
|---|---|---|
| `artifactory_status` | Check JFrog Artifactory ping and version | — |
| `artifactory_repo` | Repos, builds & artifacts: list_repos, repo_info, storage_info, list_builds, build_info, promote_build, deploy_artifact, copy_move_artifact, delete_artifact, list_users | `action`*, `params` |
| `artifactory_search` | Search & Xray: aql, gavc, pattern, property, artifact_stats, xray_summary | `action`*, `params` |
| `artifactory_batch` | Execute multiple artifactory_repo or artifactory_search steps in one MCP call | `steps`* |
| `artifactory_oauth` | Manage optional OAuth 2.1 + PKCE SSO authentication for artifactory-mcp (status, login, logout) | `action`*, `scope` |

*Parameters marked with `*` are required.*

## Environment Variables

| Variable | Required | Secret | Description |
|---|---|---|---|
| `ARTIFACTORY_TOKEN` | No | Yes | Configuration value for ARTIFACTORY_TOKEN |
| `ARTIFACTORY_URL` | No | No | Configuration value for ARTIFACTORY_URL |
| `ARTIFACTORY_VERIFY_SSL` | No | No | Configuration value for ARTIFACTORY_VERIFY_SSL |
| `ARTIFACTORY_OAUTH_CLIENT_ID` | No | No | OAuth 2.1 + PKCE client ID for optional SSO login |
| `ARTIFACTORY_OAUTH_AUTH_URL` | No | No | OAuth 2.1 authorization endpoint URL |
| `ARTIFACTORY_OAUTH_TOKEN_URL` | No | No | OAuth 2.1 token endpoint URL |
| `ARTIFACTORY_OAUTH_TOKEN` | No | Yes | Direct OAuth Bearer token (optional) |

## Enterprise SSO (OAuth 2.1 + PKCE) — Optional

Static API key / token auth remains the **default** — if you configure your standard API token env var, no OAuth setup is required.

For enterprise SSO (Okta, Microsoft Entra ID, Google Workspace, Ping, or native OIDC), configure:

```bash
export ARTIFACTORY_OAUTH_CLIENT_ID="your-public-client-id"
export ARTIFACTORY_OAUTH_AUTH_URL="https://sso.example.com/oauth2/authorize"
export ARTIFACTORY_OAUTH_TOKEN_URL="https://sso.example.com/oauth2/token"
export ARTIFACTORY_OAUTH_SCOPE="openid profile email"  # optional
```

Then invoke the `artifactory_oauth` tool with `{"action": "login"}` to complete browser PKCE login (tokens are cached locally with `0600` permissions and auto-refreshed), or pass a gateway-issued token via `ARTIFACTORY_OAUTH_TOKEN`.

## Security & License

- Scanned with `bandit` and tested with `pytest` on every commit via GitHub Actions CI.
- Dependabot vulnerability alerts and automated security updates enabled.
- **License:** MIT — see [LICENSE](LICENSE).

<!-- mcp-name: io.github.YashkumarNavadiya/artifactory-mcp -->
