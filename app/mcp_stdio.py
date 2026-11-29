"""Bounded subprocess helper for exercising a real MCP stdio server."""

import json
import queue
import subprocess
import sys
import tempfile
import threading


class StdioServer:
    def __init__(self, path, *, extra_args=(), env=None):
        self.stderr = tempfile.TemporaryFile(mode="w+t", encoding="utf-8")
        self.process = subprocess.Popen(
            [sys.executable, str(path), *extra_args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.stderr,
            text=True,
            encoding="utf-8",
            bufsize=1,
            env=env,
        )
        self.lines = queue.Queue()
        self.reader = threading.Thread(target=self._read_lines, daemon=True)
        self.reader.start()

    def _read_lines(self):
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def request(self, message, timeout=10):
        self.notify(message)
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty as exc:
            raise TimeoutError(f"server did not reply to {message.get('method')}") from exc
        if line is None:
            raise RuntimeError(f"server exited before replying to {message.get('method')}")
        try:
            response = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"non-JSON output on protocol stdout: {line!r}") from exc
        if response.get("id") != message["id"]:
            raise ValueError(f"unexpected response ID: {response!r}")
        return response

    def notify(self, message):
        self.process.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        self.process.stdin.flush()

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        self.reader.join(timeout=5)
        self.process.stdout.close()
        self.stderr.close()

    def diagnostics(self):
        self.stderr.flush()
        self.stderr.seek(0)
        return self.stderr.read()


def modern_request(request_id, method, params=None):
    params = dict(params or {})
    params["_meta"] = {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
