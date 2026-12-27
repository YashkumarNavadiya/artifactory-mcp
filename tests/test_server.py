import json
import os
from unittest.mock import MagicMock, patch
from artifactory_mcp.server import TOOLS, handle_rpc_request


def test_artifactory_mocked_rest():
    assert len(TOOLS) == 4
    os.environ["ARTIFACTORY_URL"] = "https://artifactory.example.com/artifactory"
    os.environ["ARTIFACTORY_TOKEN"] = "test-token"

    mock_resp = MagicMock()
    mock_resp.__enter__.return_value = mock_resp
    mock_resp.read.return_value = json.dumps({"results": [{"repo": "libs-release", "name": "app.jar"}]}).encode("utf-8")

    with patch("artifactory_mcp.server.urllib.request.urlopen", return_value=mock_resp):
        res = handle_rpc_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "artifactory_search", "arguments": {"action": "aql", "params": {"query": 'items.find({"repo":"libs-release"})'}}}})
        data = json.loads(res["result"]["content"][0]["text"])
        assert data["results"][0]["name"] == "app.jar"
