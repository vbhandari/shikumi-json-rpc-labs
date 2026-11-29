"""Check bounded retry, real conformance probes and early SSE disconnect."""

import importlib.util
import json
import os
import subprocess
import sys

import httpx
from local_http_server import HttpServer
from task_client import stream_trip


def main(client_path, server_path):
    spec = importlib.util.spec_from_file_location("resilience", client_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {client_path}")
    learner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(learner)

    attempts, delays = [], []

    def transient():
        attempts.append(1)
        if len(attempts) < 3:
            raise httpx.ReadTimeout("simulated timeout")
        return {"result": {"id": "task"}}

    assert learner.retry_read(transient, "GetTask", sleep=delays.append, jitter=lambda: 1) == {
        "result": {"id": "task"}
    }
    assert len(attempts) == 3 and delays == [0.1, 0.2]

    def failure(status):
        response = httpx.Response(status, request=httpx.Request("POST", "http://127.0.0.1/"))
        raise httpx.HTTPStatusError("status", request=response.request, response=response)

    status_attempts, status_delays = [], []

    def service_unavailable():
        status_attempts.append(1)
        if len(status_attempts) == 1:
            failure(503)
        return {"result": {"id": "task"}}

    learner.retry_read(
        service_unavailable, "GetTask", sleep=status_delays.append, jitter=lambda: 1
    )
    assert len(status_attempts) == 2 and status_delays == [0.1]

    exhausted_attempts, exhausted_delays = [], []

    def always_timeout():
        exhausted_attempts.append(1)
        raise httpx.ReadTimeout("still unavailable")

    try:
        learner.retry_read(
            always_timeout, "GetTask", sleep=exhausted_delays.append,
            jitter=lambda: 1, max_attempts=2,
        )
    except httpx.ReadTimeout:
        assert len(exhausted_attempts) == 2 and exhausted_delays == [0.1]
    else:
        raise AssertionError("Exhausted retries must propagate the final error")

    for operation, method, error in (
        (lambda: failure(400), "GetTask", httpx.HTTPStatusError),
        (lambda: {"error": {"code": -32001}}, "GetTask", RuntimeError),
        (lambda: {}, "GetTask", ValueError),
        (lambda: {"result": {}}, "SendMessage", ValueError),
    ):
        try:
            learner.retry_read(operation, method, sleep=lambda _delay: None)
        except error:
            pass
        else:
            raise AssertionError(f"Expected {error.__name__}")

    server = HttpServer(server_path, extra_args=(), endpoint="")
    try:
        with httpx.Client(timeout=10, trust_env=False) as client:
            probes = learner.conformance_probes(client, server.url)
            assert probes["parse_error"]["error"]["code"] == -32700
            assert probes["parse_error"]["id"] is None
            assert probes["empty_batch"]["error"]["code"] == -32600
            assert probes["unknown_method"]["error"]["code"] == -32601
            assert probes["unknown_method"]["id"] == 5
            assert probes["boolean_id"]["error"]["code"] == -32600
            assert probes["notification"]["error"]["code"] == -32001
            assert probes["notification"]["id"] is None

            events = stream_trip(client, server.url, "Seoul")
            complete = learner.recover_task(client, server.url, events)
            assert complete["source"] == "stream" and complete["state"] == "TASK_STATE_COMPLETED"
            partial = learner.stream_first_events(client, server.url, "Lima", 3)
            assert len(partial) == 3
            task_id = partial[0]["result"]["task"]["id"]
            try:
                learner.require_terminal(partial)
            except learner.IncompleteStreamError as exc:
                assert exc.task_id == task_id
            else:
                raise AssertionError("A stream without a terminal event must be reported")
            recovered = learner.recover_task(client, server.url, partial)
            assert recovered["source"] == "GetTask" and recovered["task_id"] == task_id
            assert recovered["state"] in {"TASK_STATE_WORKING", "TASK_STATE_COMPLETED"}
            mutated = json.loads(json.dumps(events))
            mutated[1]["result"]["statusUpdate"]["taskId"] = "different"
            try:
                learner.require_terminal(mutated)
            except ValueError:
                pass
            else:
                raise AssertionError("A mismatched task ID must be rejected")

        process = subprocess.run(
            [sys.executable, client_path, "--url", server.url],
            capture_output=True, text=True, encoding="utf-8", timeout=30, check=False,
            env=os.environ.copy(),
        )
        if process.returncode:
            raise RuntimeError(f"resilience command failed:\n{process.stderr}")
        report = json.loads(process.stdout)
        assert report["complete"]["source"] == "stream"
        assert report["interrupted"]["source"] == "GetTask"
        print("PASS: conformance, bounded retries and real interrupted-stream recovery")
    except Exception:
        diagnostics = server.diagnostics()
        if diagnostics:
            print("Server stderr:\n" + diagnostics, file=sys.stderr)
        raise
    finally:
        server.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_resilience.py CLIENT A2A_SERVER")
    main(sys.argv[1], sys.argv[2])
