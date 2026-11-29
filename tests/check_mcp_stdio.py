"""Exercise a learner's server using actual MCP 2026-07-28 JSON-RPC messages."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from mcp_stdio import StdioServer, modern_request


def main(path):
    server = StdioServer(path)
    try:
        discovery = server.request(modern_request(1, "server/discover"))["result"]
        assert "2026-07-28" in discovery["supportedVersions"], discovery
        assert discovery["resultType"] == "complete", discovery

        listing = server.request(modern_request(2, "tools/list"))["result"]
        tools = {tool["name"]: tool for tool in listing["tools"]}
        assert {"add", "get_weather"} <= tools.keys(), tools.keys()
        assert set(tools["add"]["inputSchema"]["required"]) == {"a", "b"}
        weather_fields = tools["get_weather"]["outputSchema"]["properties"]
        assert weather_fields["city"]["type"] == "string"
        assert weather_fields["temp_c"]["type"] == "number"

        for request_id, a, b in ((3, 20, 22), (4, -5, 2)):
            result = server.request(modern_request(
                request_id, "tools/call", {"name": "add", "arguments": {"a": a, "b": b}}
            ))["result"]
            assert result["structuredContent"] == {"result": a + b}, result
            assert result["isError"] is False, result

        for request_id, city in ((5, "Austin"), (6, "Oslo")):
            result = server.request(modern_request(
                request_id, "tools/call", {"name": "get_weather", "arguments": {"city": city}}
            ))["result"]
            assert result["structuredContent"] == {"city": city, "temp_c": 21.5}, result

        invalid = server.request(modern_request(
            7, "tools/call", {"name": "add", "arguments": {"a": "not-an-integer", "b": 1}}
        ))["result"]
        assert invalid["isError"] is True, invalid

        missing = server.request(modern_request(
            8, "tools/call", {"name": "does_not_exist", "arguments": {}}
        ))["result"]
        assert missing["isError"] is True, missing
        assert "Unknown tool" in missing["content"][0]["text"], missing

        unknown_method = server.request(modern_request(9, "no/such/method"))
        assert unknown_method["error"]["code"] == -32601, unknown_method
        print("PASS: real stdio discovery, schemas, calls and pinned-SDK errors")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_mcp_stdio.py WEATHER_SERVER")
    main(sys.argv[1])
