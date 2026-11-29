"""Check state authentication, expiration and loopback HTTP guards."""

import base64
import importlib.util
import json
import subprocess
import sys

import httpx
from local_http_server import HttpServer


def reject(call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError from {call.__name__}")


def main(client_path, server_path):
    spec = importlib.util.spec_from_file_location("secure_state", client_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {client_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    key = b"this-is-only-a-test-key-32-bytes-long"
    state = {"booking": "demo", "party": 4}
    token = module.seal_state(key, state, now=1000, ttl=60)
    assert module.open_state(key, token, now=1000) == state
    assert module.open_state(key, token, now=1059) == state
    reject(module.open_state, key, token, now=1060)
    reject(module.open_state, key, token, now=999)
    reject(module.open_state, b"a-different-32-byte-test-key-value", token, now=1000)
    parts = token.split(".")
    parts[1] = ("A" if parts[1][0] != "A" else "B") + parts[1][1:]
    reject(module.open_state, key, ".".join(parts), now=1000)
    reject(module.open_state, key, "v1.bad!.bad", now=1000)
    reject(module.open_state, key, "v2.a.b", now=1000)
    reject(module.seal_state, b"short", state, now=1000, ttl=60)
    reject(module.seal_state, key, state, now=1000, ttl=0)
    reject(module.seal_state, key, state, now=1000, ttl=901)
    reject(module.seal_state, key, {"data": "x" * 4096}, now=1000, ttl=60)
    reject(module.seal_state, key, {"data": float("nan")}, now=1000, ttl=60)
    payload = token.split(".")[1]
    decoded = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
    assert b"booking" in decoded  # HMAC does not encrypt.

    guard = module.guard_request
    assert guard("127.0.0.1:8314", None, 8314) == 200
    assert guard("LOCALHOST:8314", "http://localhost:8314", 8314) == 200
    assert guard("localhost.evil.example:8314", None, 8314) == 421
    assert guard("127.0.0.1:8315", None, 8314) == 421
    assert guard("127.0.0.1:8314", "http://localhost.evil.example:8314", 8314) == 403
    assert guard("127.0.0.1:8314", "null", 8314) == 403
    reject(guard, "localhost:0", None, 0)
    command = subprocess.run(
        [sys.executable, client_path], capture_output=True, text=True,
        encoding="utf-8", timeout=10, check=False,
    )
    if command.returncode:
        raise RuntimeError(f"state command failed:\n{command.stderr}")
    report = json.loads(command.stdout)
    assert (report["valid"], report["bad_host"], report["bad_origin"]) == (200, 421, 403)

    server = HttpServer(server_path)
    try:
        body = {
            "jsonrpc": "2.0", "id": 1, "method": "tools/list",
            "params": {"_meta": {
                "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientCapabilities": {},
            }},
        }
        headers = {
            "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/list",
            "Accept": "application/json, text/event-stream",
        }
        with httpx.Client(timeout=10, trust_env=False) as client:
            assert client.post(server.url, json=body, headers=headers).status_code == 200
            assert client.post(server.url, json=body, headers={
                **headers, "Origin": "http://evil.example"
            }).status_code == 403
            assert client.post(server.url, json=body, headers={
                **headers, "Host": f"evil.example:{server.port}"
            }).status_code == 421
        print("PASS: HMAC state, expiry, exact guards and live MCP protections")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_state_security.py CLIENT MCP_SERVER")
    main(sys.argv[1], sys.argv[2])
