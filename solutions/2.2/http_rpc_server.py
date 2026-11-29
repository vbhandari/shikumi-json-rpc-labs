#!/usr/bin/env python3
"""A small loopback HTTP profile to inspect JSON-RPC, notifications and SSE."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def dispatch(message):
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Invalid Request"}, "id": None}
    request_id = message.get("id")
    has_id = "id" in message
    if not isinstance(message.get("method"), str):
        return {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Invalid Request"},
                "id": request_id if has_id else None}
    if not has_id:
        return None
    if message["method"] != "echo":
        return {"jsonrpc": "2.0", "error": {"code": -32601, "message": "Method not found"},
                "id": request_id}
    params = message.get("params")
    if not isinstance(params, dict) or set(params) != {"value"}:
        return {"jsonrpc": "2.0", "error": {"code": -32602, "message": "Invalid params"},
                "id": request_id}
    return {"jsonrpc": "2.0", "result": {"value": params["value"]}, "id": request_id}


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body=b"", content_type="application/json"):
        self.send_response(status)
        if body:
            self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_POST(self):
        origin = self.headers.get("Origin")
        allowed = {f"http://127.0.0.1:{self.server.server_port}",
                   f"http://localhost:{self.server.server_port}"}
        if origin is not None and origin not in allowed:
            self._send(403, b"Origin not allowed", "text/plain")
            return
        if self.path not in ("/rpc", "/events"):
            self._send(404, b"not found", "text/plain")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 1 or size > 1024 * 1024:
                raise ValueError("invalid Content-Length")
            message = json.loads(self.rfile.read(size))
        except (ValueError, json.JSONDecodeError):
            payload = json.dumps({
                "jsonrpc": "2.0",
                "error": {"code": -32700, "message": "Parse error"},
                "id": None,
            }, separators=(",", ":")).encode()
            self._send(400, payload)
            return

        result = dispatch(message)
        if result is None:
            self._send(202)
            return
        payload = json.dumps(result, separators=(",", ":")).encode()
        if self.path == "/events":
            event = b"event: message\ndata: " + payload + b"\n\n"
            self._send(200, event, "text/event-stream")
        else:
            self._send(200, payload)

    def log_message(self, fmt, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8312)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"LISTENING {server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
