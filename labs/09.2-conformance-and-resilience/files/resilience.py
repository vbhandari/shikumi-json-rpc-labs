"""Probe A2A conformance and recover from an interrupted event stream."""

import argparse
import json
import random
import time

import httpx

from agent_client import call_rpc, message_params
from task_client import read_sse_events, stream_trip


class IncompleteStreamError(Exception):
    def __init__(self, task_id):
        super().__init__(f"Stream ended before a terminal state for {task_id}")
        self.task_id = task_id


def conformance_probes(client, base_url):
    """Return envelopes for malformed and unusual A2A JSON-RPC requests."""
    raise NotImplementedError("TODO: probe the live A2A endpoint")


def retry_read(operation, method, *, sleep=time.sleep, jitter=lambda: random.uniform(0.5, 1.5),
               max_attempts=3):
    """Retry only a read-only GetTask after bounded transient failures."""
    raise NotImplementedError("TODO: retry safe transient failures with bounded backoff")


def stream_first_events(client, base_url, destination, count):
    """Close a real SSE response after count complete data events."""
    raise NotImplementedError("TODO: stop reading an actual A2A stream early")


def require_terminal(events):
    """Return task ID/state or raise IncompleteStreamError with the task ID."""
    raise NotImplementedError("TODO: distinguish a complete stream from an interruption")


def recover_task(client, base_url, events):
    """Use GetTask when a stream ends before a terminal state."""
    raise NotImplementedError("TODO: recover an interrupted task by ID")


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
