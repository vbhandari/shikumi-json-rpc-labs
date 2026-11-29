import http.client
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.environ.get(
    "SHIKUMI_HTTP_SERVER", os.path.join(REPO, "solutions", "2.2", "http_rpc_server.py")
)


class HttpProfileTests(unittest.TestCase):
    def setUp(self):
        self.stderr = tempfile.TemporaryFile(mode="w+t", encoding="utf-8")
        self.server = subprocess.Popen(
            [sys.executable, SERVER, "--port", "0"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=self.stderr,
            text=True, encoding="utf-8",
        )
        self.addCleanup(self.stop_server)
        lines = queue.Queue()
        reader = threading.Thread(target=lambda: lines.put(self.server.stdout.readline()), daemon=True)
        reader.start()
        try:
            ready = lines.get(timeout=10).strip()
        except queue.Empty:
            self.fail("HTTP server did not announce its listening port")
        if not ready.startswith("LISTENING "):
            self.stderr.flush()
            self.stderr.seek(0)
            self.fail(f"Invalid startup line {ready!r}: {self.stderr.read()}")
        self.port = int(ready.removeprefix("LISTENING "))
        self.assertTrue(1 <= self.port <= 65535)

    def stop_server(self):
        if self.server.poll() is None:
            self.server.terminate()
        try:
            self.server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.server.kill()
            self.server.wait(timeout=5)
        self.server.stdout.close()
        self.stderr.close()

    def post(self, path, message, origin=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        headers = {"Content-Type": "application/json"}
        if origin is not None:
            headers["Origin"] = origin
        conn.request("POST", path, json.dumps(message), headers)
        response = conn.getresponse()
        result = response.status, response.getheader("Content-Type"), response.read()
        conn.close()
        return result

    def test_request_notification_sse_and_origin(self):
        request = {
            "jsonrpc": "2.0",
            "method": "echo",
            "params": {"value": "hello"},
            "id": 1,
        }
        origin = f"http://127.0.0.1:{self.port}"
        status, content_type, body = self.post("/rpc", request, origin)
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("application/json"))
        self.assertEqual(json.loads(body), {
            "jsonrpc": "2.0", "result": {"value": "hello"}, "id": 1
        })

        notification = dict(request)
        notification.pop("id")
        status, _, body = self.post("/rpc", notification, origin)
        self.assertEqual((status, body), (202, b""))

        status, content_type, body = self.post("/events", request, origin)
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/event-stream"))
        self.assertIn(b"event: message\ndata: ", body)

        status, _, _ = self.post("/rpc", request, "http://evil.example")
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
