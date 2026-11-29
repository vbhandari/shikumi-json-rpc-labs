"""Check HTTP observations and stdio-era behavior against the real MCP SDK."""

import json
import os
from pathlib import Path
import subprocess
import sys

from local_http_server import HttpServer


def main(server_path, client_path):
    server = HttpServer(server_path)
    try:
        env = os.environ.copy()
        app_dir = str(Path(server_path).resolve().parent)
        env["PYTHONPATH"] = os.pathsep.join(filter(None, (app_dir, env.get("PYTHONPATH"))))
        process = subprocess.run(
            [sys.executable, client_path, "--url", server.url, "--server", server_path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
            env=env,
            check=False,
        )
        if process.returncode:
            raise RuntimeError(f"probe failed:\n{process.stderr}")
        report = json.loads(process.stdout)
        http = report["http"]
        assert http["discover"]["status"] == 200
        assert "2026-07-28" in http["discover"]["body"]["result"]["supportedVersions"]
        assert http["add"]["status"] == 200
        assert http["add"]["body"]["result"]["structuredContent"]["result"] == 42
        for key in ("missing_method", "wrong_name"):
            assert http[key]["status"] == 400, http[key]
            assert http[key]["body"]["error"]["code"] == -32020, http[key]
        assert http["notification"] == {"status": 202, "body": None}
        assert http["batch"]["status"] == 400 and http["batch"]["body"]["error"]["code"] == -32600
        assert (http["invalid_json"]["status"] == 400
                and http["invalid_json"]["body"]["error"]["code"] == -32700)
        assert http["bad_origin"]["status"] == 403
        assert http["get"]["status"] == 400 and http["get"]["body"]["error"]["code"] == -32600

        stdio = report["stdio"]
        assert stdio["modern_ping"]["error"]["code"] == -32601
        assert stdio["modern_initialize"]["error"]["code"] == -32022
        assert stdio["legacy_initialize"]["result"]["protocolVersion"] == "2025-11-25"
        assert stdio["legacy_ping"]["result"] == {}
        assert {"add", "get_weather"} <= {
            tool["name"] for tool in stdio["legacy_tools"]["result"]["tools"]
        }
        print("PASS: nine live HTTP probes and modern/legacy stdio connections")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_mcp_http.py SERVER CLIENT")
    main(sys.argv[1], sys.argv[2])
