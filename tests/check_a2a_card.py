"""Exercise an A2A learner client against the pinned SDK server."""

import importlib.util
import json
import subprocess
import sys

import httpx
from local_http_server import HttpServer


def load_client(path):
    spec = importlib.util.spec_from_file_location("agent_client", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(server_path, client_path):
    server = HttpServer(server_path, extra_args=(), endpoint="")
    try:
        client_module = load_client(client_path)
        with httpx.Client(timeout=10, trust_env=False) as client:
            card = client_module.fetch_card(client, server.url)
            assert card["name"] == "Shikumi Trip Planner"
            assert card["capabilities"]["streaming"] is True
            assert card["supportedInterfaces"][0]["protocolVersion"] == "1.0"
            assert card["supportedInterfaces"][0]["url"] == server.url + "/"
            first = client_module.message_params("Plan a trip to Oslo")
            second = client_module.message_params("Plan a trip to Lima")
            assert first["message"]["messageId"] != second["message"]["messageId"]
            assert first["message"]["role"] == "ROLE_USER"
            result = client_module.call_rpc(
                client, server.url, "SendMessage", first, "check-send"
            )
            assert result["id"] == "check-send"
            task = result["result"]["task"]
            assert task["status"]["state"] == "TASK_STATE_COMPLETED"
            assert "Oslo" in json.dumps(task["artifacts"])
            lookup = client_module.call_rpc(
                client, server.url, "GetTask", {"id": task["id"]}, 42
            )
            assert lookup["id"] == 42 and lookup["result"]["id"] == task["id"]
            assert client_module.call_rpc(
                client, server.url, "GetTask", {"id": "missing"}, "not-found"
            )["error"]["code"] == -32001
            assert client_module.call_rpc(
                client, server.url, "GetTask", {"id": task["id"]}, "no-header", version=None
            )["error"]["code"] == -32009
            assert client_module.call_rpc(
                client, server.url, "message/send", second, "old-method"
            )["error"]["code"] == -32601
            resume = client_module.message_params("Oslo", task_id="task-x", context_id="ctx-y")
            assert resume["message"]["taskId"] == "task-x"
            assert resume["message"]["contextId"] == "ctx-y"
        process = subprocess.run(
            [sys.executable, client_path, "--url", server.url],
            capture_output=True, text=True, encoding="utf-8", timeout=30, check=False,
        )
        if process.returncode:
            raise RuntimeError(f"client command failed:\n{process.stderr}")
        report = json.loads(process.stdout)
        assert report["send"]["result"]["task"]["id"] == report["lookup"]["result"]["id"]
        assert report["no_version"]["error"]["code"] == -32009
        assert report["old_method"]["error"]["code"] == -32601
        print("PASS: live discovery, correlated requests, task lookup and errors")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_a2a_card.py SERVER CLIENT")
    main(sys.argv[1], sys.argv[2])
