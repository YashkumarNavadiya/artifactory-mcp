# artifactory-mcp

[![Artifactory MCP server](https://mcprush.com/badge/artifactory-mcp/card.svg)](https://mcprush.com/to/artifactory-mcp?ref=badge)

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
