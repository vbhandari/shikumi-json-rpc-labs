"""Start a course HTTP server on an ephemeral loopback port."""

import socket
import subprocess
import sys
import tempfile
import time


class HttpServer:
    def __init__(self, path, *, extra_args=("--http",), endpoint="/mcp", executable=None):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}{endpoint}"
        self.stderr = tempfile.TemporaryFile(mode="w+t", encoding="utf-8")
        self.process = subprocess.Popen(
            [executable or sys.executable, str(path), *extra_args, "--port", str(self.port)],
            stdout=subprocess.DEVNULL,
            stderr=self.stderr,
        )
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise RuntimeError(f"HTTP server exited during startup:\n{self.diagnostics()}")
                try:
                    with socket.create_connection(("127.0.0.1", self.port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise TimeoutError(f"HTTP server did not start:\n{self.diagnostics()}")
        except Exception:
            self.close()
            raise

    def diagnostics(self):
        self.stderr.flush()
        self.stderr.seek(0)
        return self.stderr.read()

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)
        self.stderr.close()
