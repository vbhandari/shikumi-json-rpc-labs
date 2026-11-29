"""Exercise A2A streaming, task continuation and errors against the SDK."""

import importlib.util
import json
import os
import subprocess
import sys

import httpx
from local_http_server import HttpServer


def load_client(path):
    spec = importlib.util.spec_from_file_location("task_client", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Lines:
    def __init__(self, lines):
        self.lines = lines

    def iter_lines(self):
        return iter(self.lines)


def main(server_path, client_path):
    server = HttpServer(server_path, extra_args=(), endpoint="")
    try:
        learner = load_client(client_path)
        split = Lines([": comment", "event: message", 'data: {"id":', 'data: 7}', ""])
        assert learner.read_sse_events(split) == [{"id": 7}]
        try:
            learner.read_sse_events(Lines(['data: {"id":7}']))
        except ValueError:
            pass
        else:
            raise AssertionError("A truncated SSE frame must be reported")

        with httpx.Client(timeout=10, trust_env=False) as client:
            events = learner.stream_trip(client, server.url, "Seoul")
            assert len(events) == 6 and all(event["id"] == "stream-1" for event in events)
            first = events[0]["result"]["task"]
            assert first["status"]["state"] == "TASK_STATE_SUBMITTED"
            assert events[1]["result"]["statusUpdate"]["status"]["state"] == "TASK_STATE_WORKING"
            updates = [event["result"]["artifactUpdate"] for event in events[2:5]]
            assert all(update["taskId"] == first["id"] for update in updates)
            assert "Seoul" in json.dumps(updates)
            last = events[-1]["result"]["statusUpdate"]
            assert last["taskId"] == first["id"]
            assert last["status"]["state"] == "TASK_STATE_COMPLETED"
            for destination in ("Rome", "Lisbon"):
                observed = learner.pause_and_resume(client, server.url, destination)
                paused, resumed = observed["paused"], observed["resumed"]
                assert paused["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"
                assert resumed["status"]["state"] == "TASK_STATE_COMPLETED"
                assert paused["id"] == resumed["id"]
                assert paused["contextId"] == resumed["contextId"]
                assert destination in json.dumps(resumed["artifacts"])
                assert observed["lookup"]["result"]["id"] == paused["id"]
                assert observed["cancel_completed"]["error"]["code"] == -32002
                assert observed["unknown_task"]["error"]["code"] == -32001
                assert observed["resend_completed"]["error"]["code"] == -32004

        process = subprocess.run(
            [sys.executable, client_path, "--url", server.url, "--destination", "Lima"],
            capture_output=True, text=True, encoding="utf-8", timeout=30, check=False,
            env=os.environ.copy(),
        )
        if process.returncode:
            raise RuntimeError(f"task client command failed:\n{process.stderr}")
        report = json.loads(process.stdout)
        assert len(report["events"]) == 6
        assert "Lima" in json.dumps(report["task"]["resumed"]["artifacts"])
        print("PASS: live streaming, task continuation and task errors")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_a2a_tasks.py SERVER CLIENT")
    main(sys.argv[1], sys.argv[2])
