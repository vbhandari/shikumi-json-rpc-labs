"""Check a learner's MCP elicitation client against the pinned SDK server."""

import json
import subprocess
import sys

import httpx

from local_http_server import HttpServer

HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
    "MCP-Protocol-Version": "2026-07-28",
    "Mcp-Method": "tools/call",
    "Mcp-Name": "book_table",
}
META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {"elicitation": {"form": {}}},
}


def check_client(url, path, restaurant, size):
    process = subprocess.run(
        [sys.executable, path, "--url", url, "--restaurant", restaurant, "--size", str(size)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    if process.returncode:
        raise RuntimeError(f"booking client failed:\n{process.stderr}")
    messages = json.loads(process.stdout)
    first, second = messages["first"], messages["second"]
    assert first["id"] == 1 and second["id"] == 2, messages
    first_result = first["result"]
    assert first_result["resultType"] == "input_required", first
    assert isinstance(first_result["requestState"], str) and first_result["requestState"]
    requests = first_result["inputRequests"]
    assert len(requests) == 1, requests
    request = next(iter(requests.values()))
    assert request["method"] == "elicitation/create", request
    assert request["params"]["requestedSchema"]["properties"]["size"]["type"] == "integer"
    result = second["result"]
    assert result["resultType"] == "complete" and result["isError"] is False, second
    assert result["structuredContent"]["result"] == f"Booked {restaurant} for {size}", second
    return first_result


def check_tampered_state(url, first_result):
    key = next(iter(first_result["inputRequests"]))
    state = first_result["requestState"]
    # Change an interior authenticated character without depending on base64 padding.
    offset = len(state) // 2
    replacement = "A" if state[offset] != "A" else "B"
    tampered = state[:offset] + replacement + state[offset + 1:]
    request = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "book_table",
            "arguments": {"restaurant": "Nopa"},
            "inputResponses": {key: {"action": "accept", "content": {"size": 4}}},
            "requestState": tampered,
            "_meta": META,
        },
    }
    with httpx.Client(timeout=10, trust_env=False) as client:
        response = client.post(url, headers=HEADERS, json=request)
    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == -32602, response.text


def check_progress(url):
    headers = dict(HEADERS, **{"Mcp-Name": "long_forecast"})
    meta = dict(META, progressToken="lab-progress")
    request = {
        "jsonrpc": "2.0",
        "id": 9,
        "method": "tools/call",
        "params": {"name": "long_forecast", "arguments": {"city": "Austin"}, "_meta": meta},
    }
    with httpx.Client(timeout=10, trust_env=False) as client:
        response = client.post(url, headers=headers, json=request)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream"), response.headers
    messages = [
        json.loads(line.removeprefix("data:").strip())
        for line in response.text.splitlines()
        if line.startswith("data:")
    ]
    progress = [message["params"] for message in messages
                if message.get("method") == "notifications/progress"]
    assert [entry["progress"] for entry in progress] == [1, 2, 3], messages
    assert all(entry["progressToken"] == "lab-progress" for entry in progress), progress
    assert messages[-1]["id"] == 9, messages
    assert messages[-1]["result"]["resultType"] == "complete", messages


def main(server_path, client_path):
    server = HttpServer(server_path)
    try:
        first = check_client(server.url, client_path, "Nopa", 4)
        check_client(server.url, client_path, "Orchard", 2)
        check_tampered_state(server.url, first)
        check_progress(server.url)
        print("PASS: live elicitation, resume, progress and tampered-state rejection")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_mcp_mrtr.py SERVER CLIENT")
    main(sys.argv[1], sys.argv[2])
