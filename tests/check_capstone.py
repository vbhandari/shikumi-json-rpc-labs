"""Drive the learner's MCP bridge against a real A2A agent."""

import importlib.util
import os
import sys

import httpx
from local_http_server import HttpServer
from mcp_stdio import StdioServer, modern_request


def main(client_path, a2a_path):
    spec = importlib.util.spec_from_file_location("bridge", client_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {client_path}")
    learner = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = learner
    spec.loader.exec_module(learner)
    for bad in (
        "http://evil.example:8315", "http://127.0.0.1.evil.example:8315",
        "http://user@127.0.0.1:8315", "https://127.0.0.1:8315",
        "http://127.0.0.1:8315/path",
    ):
        try:
            learner.validate_agent_url(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Unsafe endpoint accepted: {bad}")

    agent = HttpServer(a2a_path, extra_args=(), endpoint="")
    bridge = None
    try:
        bridge = StdioServer(client_path, extra_args=("--a2a-url", agent.url), env=os.environ.copy())
        discovery = bridge.request(modern_request(1, "server/discover"))
        assert "2026-07-28" in discovery["result"]["supportedVersions"]
        tools = bridge.request(modern_request(2, "tools/list"))["result"]["tools"]
        plan = next(tool for tool in tools if tool["name"] == "plan_trip")
        assert "destination" in plan["inputSchema"]["required"]
        for request_id, destination in ((3, "Kyoto"), (4, "Oslo")):
            reply = bridge.request(modern_request(
                request_id, "tools/call",
                {"name": "plan_trip", "arguments": {"destination": destination}},
            ))["result"]
            assert reply["isError"] is False, reply
            task = reply["structuredContent"]
            assert task["state"] == "TASK_STATE_COMPLETED"
            assert f"Destination: {destination}" in task["plan"]
            with httpx.Client(timeout=10, trust_env=False) as client:
                fetched = client.post(agent.url + "/", headers={"A2A-Version": "1.0"}, json={
                    "jsonrpc": "2.0", "id": "get", "method": "GetTask",
                    "params": {"id": task["task_id"]},
                })
                fetched.raise_for_status()
                assert fetched.json()["result"]["contextId"] == task["context_id"]
        for request_id, destination in ((5, ""), (6, "x" * 81), (7, "Tokyo\nOslo")):
            reply = bridge.request(modern_request(
                request_id, "tools/call",
                {"name": "plan_trip", "arguments": {"destination": destination}},
            ))["result"]
            assert reply["isError"] is True, reply

        agent.close()
        agent = None
        reply = bridge.request(modern_request(
            8, "tools/call", {"name": "plan_trip", "arguments": {"destination": "Rome"}}
        ))["result"]
        assert reply["isError"] is True, reply
        print("PASS: live MCP discovery, A2A delegation, validation and unavailable agent")
    except Exception:
        if bridge is not None:
            diagnostics = bridge.diagnostics()
            if diagnostics:
                print("Bridge stderr:\n" + diagnostics, file=sys.stderr)
        if agent is not None:
            diagnostics = agent.diagnostics()
            if diagnostics:
                print("Agent stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        if bridge is not None:
            bridge.close()
        if agent is not None:
            agent.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_capstone.py BRIDGE A2A_SERVER")
    main(sys.argv[1], sys.argv[2])
