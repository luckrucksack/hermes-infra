#!/usr/bin/env python3
"""Direct Composio MCP Google Drive bridge.
Usage: python composio_drive.py <tool_name> [json_args]
Examples:
  python composio_drive.py GOOGLEDRIVE_GET_ABOUT
  python composio_drive.py GOOGLEDRIVE_FIND_FILE '{"query": "test"}'
  python composio_drive.py GOOGLEDRIVE_LIST_SHARED_DRIVES
  python composio_drive.py GOOGLEDRIVE_CREATE_FOLDER '{"name": "my-folder"}'
"""

import json
import os
import sys
import urllib.request
import ssl

ENDPOINT = "https://backend.composio.dev/v3/mcp/aa5b4502-b7ae-4c1e-95da-bffef560ce4b/mcp"
USER_ID = "pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9"


def _load_env(path):
    """Load key=value pairs from a dotenv file into os.environ (no override)."""
    if not os.path.exists(path):
        return
    for line in open(path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k, v)


# Single source of truth: COMPOSIO_API_KEY lives in ~/.hermes/.env.
API_KEY = os.environ.get("COMPOSIO_API_KEY")
if not API_KEY:
    _load_env(os.path.expanduser("~/.hermes/.env"))
    API_KEY = os.environ.get("COMPOSIO_API_KEY")
if not API_KEY:
    raise SystemExit("COMPOSIO_API_KEY not set (expected in ~/.hermes/.env)")

FULL_URL = f"{ENDPOINT}?user_id={USER_ID}"

HEADERS = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}

ctx = ssl.create_default_context()


def mcp_call(method: str, params: dict | None = None, req_id: int = 1) -> dict:
    """Make a single MCP JSON-RPC call over HTTP SSE."""
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "id": req_id,
    }
    if params is not None:
        payload["params"] = params

    data = json.dumps(payload).encode()
    req = urllib.request.Request(FULL_URL, data=data, headers=HEADERS, method="POST")
    req.add_header("Accept", "application/json, text/event-stream")

    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            body = resp.read().decode()
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}: {e.reason}", "body": e.read().decode()[:2000]}
    except Exception as e:
        return {"error": str(e)}

    # Parse SSE: extract "data:" lines
    results = []
    unparsed = 0
    for line in body.split("\n"):
        if line.startswith("data: "):
            try:
                results.append(json.loads(line[6:]))
            except json.JSONDecodeError:
                unparsed += 1
    if unparsed:
        print(f"composio_drive: {unparsed} SSE line(s) were not JSON", file=sys.stderr)
    if not results:
        return {"error": "No SSE data found", "raw": body[:500]}
    # Return last result (most MCP responses are single)
    return results[-1]


def call_tool(name: str, arguments: dict | None = None) -> dict:
    """Call a specific Google Drive tool."""
    return mcp_call("tools/call", {
        "name": name,
        "arguments": arguments or {},
    })


def main():
    if len(sys.argv) < 2:
        print("Usage: composio_drive.py <TOOL_NAME> [json_args]", file=sys.stderr)
        sys.exit(1)

    tool_name = sys.argv[1]
    args = {}
    if len(sys.argv) >= 3:
        args = json.loads(sys.argv[2])

    result = call_tool(tool_name, args)

    # Extract text content from MCP result
    if "result" in result:
        content = result["result"].get("content", [])
        if content and isinstance(content, list):
            for item in content:
                if item.get("type") == "text":
                    try:
                        parsed = json.loads(item["text"])
                        print(json.dumps(parsed, indent=2))
                        return
                    except json.JSONDecodeError:
                        print(item["text"])
                        return
        print(json.dumps(result["result"], indent=2))
    elif "error" in result:
        print(json.dumps(result, indent=2), file=sys.stderr)
        sys.exit(1)
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
