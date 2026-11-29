"""Check trace headers using observing proxies in front of real SDK servers."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
import subprocess
import sys
import threading

import httpx
from local_http_server import HttpServer


class CaptureProxy:
    def __init__(self, target, suffix):
        self.observed = []
        seen = self.observed

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length)
                seen.append(self.headers.get("traceparent"))
                headers = {
                    key: value for key, value in self.headers.items()
                    if key.lower() not in {"host", "content-length", "connection"}
                }
                try:
                    with httpx.Client(timeout=10, trust_env=False) as client:
                        response = client.post(target, headers=headers, content=body)
                    self.send_response(response.status_code)
                    self.send_header("Content-Type", response.headers.get("content-type", ""))
                    self.send_header("Content-Length", str(len(response.content)))
                    self.end_headers()
                    self.wfile.write(response.content)
                except httpx.HTTPError as exc:
                    self.send_error(502, str(exc))

            def log_message(self, _format, *_args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}{suffix}"

    def close(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()


def reject(parse, value):
    try:
        parse(value)
    except ValueError:
        return
    raise AssertionError(f"Expected invalid traceparent: {value!r}")


def main(client_path, mcp_path, a2a_path):
    spec = importlib.util.spec_from_file_location("trace_calls", client_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {client_path}")
    learner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(learner)
    parent = "00-11111111111111111111111111111111-2222222222222222-01"
    assert learner.parse_traceparent(parent) == ("1" * 32, "2" * 16, "01")
    for invalid in (
        None, "", "00-" + "0" * 32 + "-" + "1" * 16 + "-01",
        "00-" + "1" * 32 + "-" + "0" * 16 + "-01",
        "01-" + "1" * 32 + "-" + "2" * 16 + "-01",
        "00-" + "A" * 32 + "-" + "2" * 16 + "-01",
        parent + "-extra",
    ):
        reject(learner.parse_traceparent, invalid)

    mcp = HttpServer(mcp_path)
    a2a = None
    proxies = []
    try:
        a2a = HttpServer(a2a_path, extra_args=(), endpoint="")
        proxies.append(CaptureProxy(mcp.url, "/mcp"))
        proxies.append(CaptureProxy(a2a.url + "/", ""))
        report = learner.call_services(proxies[0].url, proxies[1].url, parent)
        assert report["mcp"]["sum"] == 42
        assert report["a2a"]["state"] == "TASK_STATE_COMPLETED"
        spans = report["spans"]
        assert [span["name"] for span in spans] == ["mcp", "a2a"]
        assert len({span["span_id"] for span in spans} | {"2" * 16}) == 3
        for span, proxy in zip(spans, proxies):
            assert span["trace_id"] == "1" * 32 and span["parent_span_id"] == "2" * 16
            expected = f"00-{span['trace_id']}-{span['span_id']}-01"
            assert proxy.observed == [expected]
            assert learner.parse_traceparent(expected) == ("1" * 32, span["span_id"], "01")
        process = subprocess.run(
            [sys.executable, client_path, "--mcp-url", proxies[0].url,
             "--a2a-url", proxies[1].url, "--traceparent", parent],
            capture_output=True, text=True, encoding="utf-8", timeout=30, check=False,
            env=os.environ.copy(),
        )
        if process.returncode:
            raise RuntimeError(f"tracing command failed:\n{process.stderr}")
        assert json.loads(process.stdout)["mcp"]["sum"] == 42
        print("PASS: real MCP/A2A requests carry distinct child trace headers")
    finally:
        for proxy in proxies:
            proxy.close()
        if a2a is not None:
            a2a.close()
        mcp.close()


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: check_traceparent.py CLIENT MCP_SERVER A2A_SERVER")
    main(sys.argv[1], sys.argv[2], sys.argv[3])
