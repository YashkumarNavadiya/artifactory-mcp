from __future__ import annotations

import argparse
import json
import logging
import os
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from pathlib import Path
from typing import Any

from artifactory_mcp.http_transport import serve_http

from artifactory_mcp.oauth_pkce import TokenStore, is_token_expired, login_with_pkce, refresh_access_token

logger = logging.getLogger("artifactory_mcp")


TOOLS: list[dict[str, Any]] = [
    {
        "name": "artifactory_status",
        "description": "Check JFrog Artifactory ping and version",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "artifactory_repo",
        "description": "Repos, builds & artifacts: list_repos, repo_info, storage_info, list_builds, build_info, promote_build, deploy_artifact, copy_move_artifact, delete_artifact, list_users",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "list_repos",
                        "repo_info",
                        "storage_info",
                        "list_builds",
                        "build_info",
                        "promote_build",
                        "deploy_artifact",
                        "copy_move_artifact",
                        "delete_artifact",
                        "list_users"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "artifactory_search",
        "description": "Search & Xray: aql, gavc, pattern, property, artifact_stats, xray_summary",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "aql",
                        "gavc",
                        "pattern",
                        "property",
                        "artifact_stats",
                        "xray_summary"
                    ]
                },
                "params": {
                    "type": "object",
                    "default": {}
                }
            },
            "required": [
                "action"
            ]
        }
    },
    {
        "name": "artifactory_batch",
        "description": "Execute multiple artifactory_repo or artifactory_search steps in one MCP call",
        "inputSchema": {
            "type": "object",
            "properties": {
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object"
                    }
                }
            },
            "required": [
                "steps"
            ]
        }
    },
    {
        "name": "artifactory_oauth",
        "description": "Manage optional OAuth 2.1 + PKCE SSO authentication for artifactory-mcp (status, login, logout)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "status",
                        "login",
                        "logout"
                    ],
                    "description": "OAuth action to perform"
                },
                "scope": {
                    "type": "string",
                    "description": "Optional OAuth scopes (defaults to openid profile email)"
                }
            },
            "required": [
                "action"
            ]
        }
    }
]

def _oauth_token_store() -> TokenStore:
    custom = os.environ.get("ARTIFACTORY_OAUTH_TOKEN_FILE", "").strip()
    path = Path(custom).expanduser() if custom else Path.home() / ".config" / "artifactory-mcp" / "oauth_token.json"
    return TokenStore(path)


def _get_config() -> tuple[str, dict[str, str], ssl.SSLContext]:
    base_url = os.environ.get("ARTIFACTORY_URL", "").strip().rstrip("/")
    if not (base_url.startswith("https://") or base_url.startswith("http://")):
        raise ValueError("ARTIFACTORY_URL must be set and start with https:// or http://")
    token = os.environ.get("ARTIFACTORY_TOKEN", "").strip()
    if not token:
        raise RuntimeError("ARTIFACTORY_TOKEN must be set")
    headers = {"Accept": "application/json", "Authorization": f"Bearer {token}"}
    verify = os.environ.get("ARTIFACTORY_VERIFY_SSL", "true").strip().lower() not in ("0", "false", "no")
    ctx = ssl.create_default_context()
    if not verify:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return base_url, headers, ctx


def _art_request(path: str, method: str = "GET", raw_body: bytes | str | None = None, content_type: str = "application/json") -> Any:
    base_url, headers, ctx = _get_config()
    hdrs = dict(headers)
    data = None
    if raw_body is not None:
        hdrs["Content-Type"] = content_type
        data = raw_body.encode("utf-8") if isinstance(raw_body, str) else raw_body
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=hdrs, method=method)  # nosec B310 - validated http/https scheme
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=60) as resp:  # nosec B310
            text = resp.read().decode("utf-8")
            try:
                return json.loads(text) if text.strip() else {}
            except json.JSONDecodeError:
                return {"text": text}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Artifactory HTTP {exc.code}: {body}") from exc


def _dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "artifactory_status":
        ping = _art_request("/api/system/ping")
        ver = _art_request("/api/system/version")
        return {"ping": ping, "version": ver}

    if name == "artifactory_repo":
        act = args["action"]
        p = args.get("params", {})
        if act == "list_repos":
            q = f"?type={urllib.parse.quote(str(p['type']))}" if "type" in p else ""
            return {"repositories": _art_request(f"/api/repositories{q}")}
        if act == "repo_info":
            key = urllib.parse.quote(str(p["repo_key"]), safe="")
            return _art_request(f"/api/repositories/{key}")
        if act == "storage_info":
            return _art_request("/api/storageinfo")
        if act == "list_builds":
            return _art_request("/api/build")
        if act == "build_info":
            bname = urllib.parse.quote(str(p["build_name"]), safe="")
            bnum = urllib.parse.quote(str(p["build_number"]), safe="")
            return _art_request(f"/api/build/{bname}/{bnum}")
        if act == "promote_build":
            bname = urllib.parse.quote(str(p["build_name"]), safe="")
            bnum = urllib.parse.quote(str(p["build_number"]), safe="")
            payload = {"targetRepo": p["target_repo"], "status": p.get("status", "released"), "copy": bool(p.get("copy", True))}
            return _art_request(f"/api/build/promote/{bname}/{bnum}", method="POST", raw_body=json.dumps(payload))
        if act == "deploy_artifact":
            repo = str(p["repo_key"]).strip("/")
            target = str(p["target_path"]).lstrip("/")
            local_file = Path(str(p["local_path"])).expanduser().resolve()
            if not local_file.is_file():
                raise FileNotFoundError(f"Local file not found: {local_file}")
            return _art_request(f"/{repo}/{target}", method="PUT", raw_body=local_file.read_bytes(), content_type="application/octet-stream")
        if act == "copy_move_artifact":
            op = "move" if p.get("move") else "copy"
            src_repo = str(p["src_repo"]).strip("/")
            src_path = str(p["src_path"]).lstrip("/")
            to = urllib.parse.quote(str(p["to"]), safe="/")
            return _art_request(f"/api/{op}/{src_repo}/{src_path}?to={to}", method="POST")
        if act == "delete_artifact":
            if not p.get("confirm"):
                raise ValueError("delete_artifact requires params.confirm=true")
            repo = str(p["repo_key"]).strip("/")
            item = str(p["item_path"]).lstrip("/")
            return _art_request(f"/{repo}/{item}", method="DELETE")
        if act == "list_users":
            return {"users": _art_request("/api/security/users")}
        raise ValueError(f"Unknown repo action: {act}")

    if name == "artifactory_search":
        act = args["action"]
        p = args.get("params", {})
        if act == "aql":
            return _art_request("/api/search/aql", method="POST", raw_body=str(p["query"]), content_type="text/plain")
        if act == "gavc":
            qs = urllib.parse.urlencode({k: v for k, v in p.items() if k in ("g", "a", "v", "c", "repos")})
            return _art_request(f"/api/search/gavc?{qs}")
        if act == "pattern":
            pat = urllib.parse.quote(str(p["pattern"]), safe="")
            return _art_request(f"/api/search/pattern?pattern={pat}")
        if act == "property":
            qs = urllib.parse.urlencode({k: v for k, v in p.items()})
            return _art_request(f"/api/search/prop?{qs}")
        if act == "artifact_stats":
            repo = str(p["repo_key"]).strip("/")
            path = str(p["item_path"]).lstrip("/")
            return _art_request(f"/api/storage/{repo}/{path}?stats")
        if act == "xray_summary":
            payload = {"paths": p.get("paths", [])}
            return _art_request("/xray/api/v1/summary/artifact", method="POST", raw_body=json.dumps(payload))
        raise ValueError(f"Unknown search action: {act}")

    if name == "artifactory_oauth":
        act = args["action"]
        store = _oauth_token_store()
        if act == "status":
            tok = store.load()
            return {
                "has_cached_token": bool(tok and tok.get("access_token")),
                "expired": is_token_expired(tok) if tok else True,
                "oauth_configured": bool(os.environ.get("ARTIFACTORY_OAUTH_CLIENT_ID") and os.environ.get("ARTIFACTORY_OAUTH_AUTH_URL") and os.environ.get("ARTIFACTORY_OAUTH_TOKEN_URL")),
                "token_file": str(store.path),
            }
        if act == "logout":
            store.clear()
            return {"logged_out": True}
        if act == "login":
            cid = os.environ.get("ARTIFACTORY_OAUTH_CLIENT_ID", "").strip()
            aurl = os.environ.get("ARTIFACTORY_OAUTH_AUTH_URL", "").strip()
            turl = os.environ.get("ARTIFACTORY_OAUTH_TOKEN_URL", "").strip()
            if not (cid and aurl and turl):
                raise RuntimeError("Set ARTIFACTORY_OAUTH_CLIENT_ID, ARTIFACTORY_OAUTH_AUTH_URL, and ARTIFACTORY_OAUTH_TOKEN_URL")
            scope = str(args.get("scope") or os.environ.get("ARTIFACTORY_OAUTH_SCOPE") or "openid profile email")
            tok = login_with_pkce(auth_url=aurl, token_url=turl, client_id=cid, scope=scope, store=store)
            return {"logged_in": True, "has_refresh_token": bool(tok.get("refresh_token")), "expires_in": tok.get("expires_in")}
        raise ValueError(f"Unknown oauth action: {act}")

    if name == "artifactory_batch":
        results = []
        for idx, step in enumerate(args.get("steps", [])):
            tname = step.get("tool", "")
            if tname == "artifactory_batch":
                raise ValueError("Nested artifactory_batch not allowed")
            results.append({"step": idx, "tool": tname, "result": _dispatch_tool(tname, step.get("args", {}))})
        return {"completed": len(results), "results": results}

    raise ValueError(f"Unknown tool: {name}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}, "prompts": {}, "resources": {}}, "serverInfo": {"name": "artifactory-mcp", "version": "0.3.0"}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": [{"name": "storage_audit", "description": "Inspect Artifactory storage usage and repositories", "arguments": []}]}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": [{"uri": "artifactory://capabilities", "name": "Artifactory MCP Capabilities", "mimeType": "application/json"}]}}
    if method == "resources/read":
        uri = str((req.get("params") or {}).get("uri") or "")
        if uri == "artifactory://capabilities":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps({"tools": [t["name"] for t in TOOLS]})}]}}
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown resource: {uri}"}}
    if method == "tools/call":
        params = req.get("params", {})
        try:
            res = _dispatch_tool(params.get("name", ""), params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2)}]}}
        except Exception as exc:
            logger.exception("Tool failed")
            return {"jsonrpc": "2.0", "id": req_id, "result": {"isError": True, "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}]}}
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> None:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--http", action="store_true", help="Run Streamable HTTP transport instead of stdio")
    parser.add_argument("--host", default=os.environ.get("MCP_HTTP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MCP_HTTP_PORT", "8000")))
    args, _ = parser.parse_known_args()
    logging.basicConfig(stream=sys.stderr, level=getattr(logging, os.environ.get("LOG_LEVEL", "WARNING").upper(), logging.WARNING))
    if args.http or os.environ.get("MCP_TRANSPORT", "").strip().lower() == "http":
        serve_http(server_name="artifactory-mcp", tools_count=len(TOOLS), rpc_handler=handle_rpc_request, host=args.host, port=args.port)
        return
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
