"""Grade real bridge lifecycle, A2A streaming and MCP progress."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import queue
import sys
import threading

from local_http_server import HttpServer
from mcp_stdio import StdioServer, modern_request


def call_tool(server, request_id, name, arguments, progress_token=None):
    request = modern_request(request_id, "tools/call", {"name": name, "arguments": arguments})
    if progress_token is None:
        return server.request(request)["result"], []
    request["params"]["_meta"]["progressToken"] = progress_token
    server.notify(request)
    updates = []
    while True:
        try:
            line = server.lines.get(timeout=20)
        except queue.Empty as exc:
            raise TimeoutError("Bridge did not finish its streaming tool") from exc
        if line is None:
            raise RuntimeError("Bridge exited during streaming")
        message = json.loads(line)
        if message.get("method") == "notifications/progress":
            updates.append(message["params"])
        elif message.get("id") == request_id:
            if "error" in message:
                raise RuntimeError(f"Streaming RPC error: {message['error']}")
            return message["result"], updates
        else:
            raise ValueError(f"Unexpected bridge message: {message!r}")


class InterruptedAgent:
    def __init__(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                event = {
                    "jsonrpc": "2.0", "id": body["id"],
                    "result": {"task": {
                        "id": "incomplete-task", "contextId": "incomplete-context",
                        "status": {"state": "TASK_STATE_SUBMITTED"},
                    }},
                }
                content = ("data: " + json.dumps(event) + "\n\n").encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def log_message(self, _format, *_args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def close(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()


def result(reply):
    assert reply["isError"] is False, reply
    return reply["structuredContent"]


def main(bridge_path, agent_path):
    agent = HttpServer(agent_path, extra_args=(), endpoint="")
    bridge = None
    try:
        bridge = StdioServer(bridge_path, extra_args=("--a2a-url", agent.url), env=os.environ.copy())
        tools = bridge.request(modern_request(1, "tools/list"))["result"]["tools"]
        names = {tool["name"] for tool in tools}
        assert {"plan_trip", "start_trip", "resume_trip", "get_trip",
                "cancel_trip", "stream_trip"} <= names
        started = result(call_tool(bridge, 2, "start_trip", {})[0])
        assert started["state"] == "TASK_STATE_INPUT_REQUIRED"
        resumed = result(call_tool(bridge, 3, "resume_trip", {
            "task_id": started["task_id"], "context_id": started["context_id"],
            "destination": "Rome",
        })[0])
        assert resumed["task_id"] == started["task_id"]
        assert resumed["context_id"] == started["context_id"]
        assert resumed["state"] == "TASK_STATE_COMPLETED"
        assert "Destination: Rome" in resumed["plan"]
        fetched = result(call_tool(bridge, 4, "get_trip", {"task_id": started["task_id"]})[0])
        assert fetched["state"] == "TASK_STATE_COMPLETED"
        not_cancelable = call_tool(bridge, 5, "cancel_trip", {"task_id": started["task_id"]})[0]
        assert not_cancelable["isError"] is True
        assert "-32002" in json.dumps(not_cancelable)
        waiting = result(call_tool(bridge, 6, "start_trip", {})[0])
        canceled = result(call_tool(bridge, 7, "cancel_trip", {"task_id": waiting["task_id"]})[0])
        assert canceled["state"] == "TASK_STATE_CANCELED"
        fetched = result(call_tool(bridge, 8, "get_trip", {"task_id": waiting["task_id"]})[0])
        assert fetched["state"] == "TASK_STATE_CANCELED"
        missing = call_tool(bridge, 9, "get_trip", {"task_id": "missing"})[0]
        assert missing["isError"] is True and "-32001" in json.dumps(missing)
        reply, updates = call_tool(
            bridge, 10, "stream_trip", {"destination": "Oslo"}, progress_token="capstone"
        )
        streamed = result(reply)
        assert streamed["state"] == "TASK_STATE_COMPLETED"
        assert "Destination: Oslo" in streamed["plan"]
        assert len(updates) >= 5
        assert all(update["progressToken"] == "capstone" for update in updates)
        progress = [update["progress"] for update in updates]
        assert progress == sorted(set(progress))
        invalid = call_tool(bridge, 11, "resume_trip", {
            "task_id": "x", "context_id": "y", "destination": "",
        })[0]
        assert invalid["isError"] is True
        print("PASS: live pause/resume, lookup, cancellation and MCP progress")
    except Exception:
        if bridge is not None:
            diagnostics = bridge.diagnostics()
            if diagnostics:
                print("Bridge stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        if bridge is not None:
            bridge.close()
        agent.close()

    interrupted = InterruptedAgent()
    bridge = None
    try:
        bridge = StdioServer(
            bridge_path, extra_args=("--a2a-url", interrupted.url), env=os.environ.copy()
        )
        reply, _updates = call_tool(
            bridge, 20, "stream_trip", {"destination": "Oslo"}, progress_token="cut"
        )
        assert reply["isError"] is True
        assert "before task completion" in json.dumps(reply)
        print("PASS: interrupted downstream stream is surfaced as a tool error")
    finally:
        if bridge is not None:
            bridge.close()
        interrupted.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_capstone_extensions.py BRIDGE A2A_SERVER")
    main(sys.argv[1], sys.argv[2])
