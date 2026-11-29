"""Probe A2A conformance and recover from an interrupted event stream."""

import argparse
import json
import random
import time

import httpx

from agent_client import call_rpc, message_params
from task_client import read_sse_events, stream_trip

TERMINAL_STATES = {
    "TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED",
    "TASK_STATE_REJECTED",
}


class IncompleteStreamError(Exception):
    def __init__(self, task_id):
        super().__init__(f"Stream ended before a terminal state for {task_id}")
        self.task_id = task_id


def conformance_probes(client, base_url):
    url = base_url.rstrip("/") + "/"
    headers = {"A2A-Version": "1.0", "Content-Type": "application/json"}
    bodies = {
        "parse_error": "{bad",
        "empty_batch": "[]",
        "unknown_method": json.dumps({"jsonrpc": "2.0", "id": 5, "method": "no/such"}),
        "boolean_id": json.dumps({
            "jsonrpc": "2.0", "id": True, "method": "GetTask", "params": {"id": "missing"}
        }),
        "notification": json.dumps({
            "jsonrpc": "2.0", "method": "GetTask", "params": {"id": "missing"}
        }),
    }
    result = {}
    for name, body in bodies.items():
        response = client.post(url, content=body, headers=headers)
        response.raise_for_status()
        result[name] = response.json()
    return result


def retry_read(operation, method, *, sleep=time.sleep, jitter=lambda: random.uniform(0.5, 1.5),
               max_attempts=3):
    if method != "GetTask":
        raise ValueError("Only GetTask is safe for this retry policy")
    if (isinstance(max_attempts, bool) or not isinstance(max_attempts, int)
            or not 1 <= max_attempts <= 5):
        raise ValueError("max_attempts must be between 1 and 5")
    for attempt in range(max_attempts):
        try:
            response = operation()
            if not isinstance(response, dict):
                raise ValueError("Expected a JSON-RPC response object")
            if "error" in response:
                raise RuntimeError(f"JSON-RPC error: {response['error']}")
            if "result" not in response:
                raise ValueError("JSON-RPC response is missing result")
            return response
        except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
            if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code not in {
                429, 502, 503, 504
            }:
                raise
            if attempt + 1 == max_attempts:
                raise
            factor = jitter()
            if not 0.5 <= factor <= 1.5:
                raise ValueError("Jitter must be between 0.5 and 1.5")
            sleep(min(1.0, 0.1 * (2 ** attempt) * factor))
    raise RuntimeError("Retry loop exhausted unexpectedly")


def stream_first_events(client, base_url, destination, count):
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be a positive integer")
    body = {
        "jsonrpc": "2.0", "id": "interrupted", "method": "SendStreamingMessage",
        "params": message_params(f"Plan a trip to {destination}"),
    }

    class LimitedLines:
        def __init__(self, response):
            self.response = response

        def iter_lines(self):
            completed = 0
            has_data = False
            for line in self.response.iter_lines():
                yield line
                if line.startswith("data:"):
                    has_data = True
                if not line and has_data:
                    completed += 1
                    has_data = False
                    if completed == count:
                        return

    with client.stream(
        "POST", base_url.rstrip("/") + "/", json=body,
        headers={"A2A-Version": "1.0", "Accept": "text/event-stream"},
    ) as response:
        response.raise_for_status()
        if not response.headers.get("content-type", "").startswith("text/event-stream"):
            raise ValueError("Expected an SSE response")
        return read_sse_events(LimitedLines(response))


def require_terminal(events):
    if not events or "task" not in events[0].get("result", {}):
        raise ValueError("The first event must identify a task")
    task = events[0]["result"]["task"]
    task_id = task["id"]
    state = task["status"]["state"]
    for event in events:
        if "error" in event:
            raise RuntimeError(f"Streaming RPC error: {event['error']}")
        result = event["result"]
        if "task" in result:
            item = result["task"]
            if item["id"] != task_id:
                raise ValueError("Stream changed task ID")
            state = item["status"]["state"]
        elif "statusUpdate" in result:
            item = result["statusUpdate"]
            if item["taskId"] != task_id:
                raise ValueError("Stream changed task ID")
            state = item["status"]["state"]
        elif "artifactUpdate" in result:
            if result["artifactUpdate"]["taskId"] != task_id:
                raise ValueError("Stream changed task ID")
        else:
            raise ValueError("Unknown stream event")
    if state not in TERMINAL_STATES:
        raise IncompleteStreamError(task_id)
    return {"task_id": task_id, "state": state}


def recover_task(client, base_url, events):
    try:
        terminal = require_terminal(events)
    except IncompleteStreamError as exc:
        envelope = retry_read(
            lambda: call_rpc(client, base_url, "GetTask", {"id": exc.task_id}, "recover"),
            "GetTask",
        )
        task = envelope["result"]
        if task["id"] != exc.task_id:
            raise ValueError("GetTask returned a different task")
        return {"task_id": task["id"], "state": task["status"]["state"], "source": "GetTask"}
    return {**terminal, "source": "stream"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8315")
    args = parser.parse_args()
    with httpx.Client(timeout=10, trust_env=False) as client:
        probes = conformance_probes(client, args.url)
        complete = stream_trip(client, args.url, "Seoul")
        partial = stream_first_events(client, args.url, "Lima", 3)
        report = {
            "probes": probes,
            "complete": recover_task(client, args.url, complete),
            "interrupted": recover_task(client, args.url, partial),
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
