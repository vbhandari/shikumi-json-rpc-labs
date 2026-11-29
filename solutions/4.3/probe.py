"""Probe MCP Streamable HTTP and the modern and legacy stdio eras."""

import argparse
import json

import httpx

from mcp_stdio import StdioServer, modern_request

VERSION = "2026-07-28"


def observation(response):
    content_type = response.headers.get("content-type", "")
    if not response.content:
        body = None
    elif "application/json" in content_type:
        body = response.json()
    else:
        body = response.text
    return {"status": response.status_code, "body": body}


def http_probes(url):
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        "MCP-Protocol-Version": VERSION,
    }

    def post(client, payload, method=None, name=None, origin=None, raw=None):
        extra = {}
        if method is not None:
            extra["Mcp-Method"] = method
        if name is not None:
            extra["Mcp-Name"] = name
        if origin is not None:
            extra["Origin"] = origin
        content = json.dumps(payload) if raw is None else raw
        return observation(client.post(url, headers={**headers, **extra}, content=content))

    with httpx.Client(timeout=10, trust_env=False) as client:
        listing = modern_request(3, "tools/list")
        add = modern_request(2, "tools/call", {"name": "add", "arguments": {"a": 20, "b": 22}})
        cancel = modern_request(5, "notifications/cancelled", {"requestId": 99})
        del cancel["id"]
        return {
            "discover": post(client, modern_request(1, "server/discover"), "server/discover"),
            "add": post(client, add, "tools/call", "add"),
            "missing_method": post(client, listing),
            "wrong_name": post(client, add, "tools/call", "other"),
            "notification": post(client, cancel, "notifications/cancelled"),
            "batch": post(client, [listing], "tools/list"),
            "invalid_json": post(client, None, "tools/list", raw="{bad"),
            "bad_origin": post(client, listing, "tools/list", origin="http://evil.example"),
            "get": observation(client.get(url, headers={"Accept": "text/event-stream"})),
        }


def era_probes(server_path):
    modern = StdioServer(server_path)
    try:
        modern.request(modern_request(1, "server/discover"))
        modern_ping = modern.request(modern_request(2, "ping"))
        modern_initialize = modern.request({
            "jsonrpc": "2.0", "id": 3, "method": "initialize",
            "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                       "clientInfo": {"name": "lab", "version": "1"}},
        })
    finally:
        modern.close()

    legacy = StdioServer(server_path)
    try:
        legacy_initialize = legacy.request({
            "jsonrpc": "2.0", "id": 4, "method": "initialize",
            "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                       "clientInfo": {"name": "lab", "version": "1"}},
        })
        legacy.notify({"jsonrpc": "2.0", "method": "notifications/initialized"})
        legacy_ping = legacy.request({"jsonrpc": "2.0", "id": 5, "method": "ping"})
        legacy_tools = legacy.request({"jsonrpc": "2.0", "id": 6, "method": "tools/list"})
    finally:
        legacy.close()
    return {
        "modern_ping": modern_ping,
        "modern_initialize": modern_initialize,
        "legacy_initialize": legacy_initialize,
        "legacy_ping": legacy_ping,
        "legacy_tools": legacy_tools,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--server", required=True)
    args = parser.parse_args()
    print(json.dumps({"http": http_probes(args.url), "stdio": era_probes(args.server)}))


if __name__ == "__main__":
    main()
