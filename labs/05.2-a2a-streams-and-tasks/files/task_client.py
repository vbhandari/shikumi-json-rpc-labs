"""Stream an A2A task and resume a task that needs input."""

import argparse
import json

import httpx

from agent_client import call_rpc, message_params


def read_sse_events(response):
    """Return decoded JSON-RPC envelopes from complete SSE data frames."""
    raise NotImplementedError("TODO: parse the SSE data fields")


def stream_trip(client, base_url, destination):
    """Send SendStreamingMessage and return its decoded event envelopes."""
    raise NotImplementedError("TODO: consume a streaming trip")


def pause_and_resume(client, base_url, destination):
    """Pause, resume and query a task; return observations as a dictionary."""
    raise NotImplementedError("TODO: perform the two-turn task")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8315")
    parser.add_argument("--destination", default="Rome")
    args = parser.parse_args()
    with httpx.Client(timeout=10, trust_env=False) as client:
        events = stream_trip(client, args.url, args.destination)
        task = pause_and_resume(client, args.url, args.destination)
    print(json.dumps({"events": events, "task": task}, indent=2))


if __name__ == "__main__":
    main()
