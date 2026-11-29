"""Stream an A2A task and resume a task that needs input."""

import argparse
import json

import httpx

from agent_client import call_rpc, message_params


def read_sse_events(response):
    events = []
    data = []
    for line in response.iter_lines():
        if not line:
            if data:
                events.append(json.loads("\n".join(data)))
                data = []
        elif not line.startswith(":"):
            field, separator, value = line.partition(":")
            if field == "data":
                if separator and value.startswith(" "):
                    value = value[1:]
                data.append(value)
    if data:
        raise ValueError("SSE stream ended in the middle of an event")
    return events


def stream_trip(client, base_url, destination):
    body = {
        "jsonrpc": "2.0",
        "id": "stream-1",
        "method": "SendStreamingMessage",
        "params": message_params(f"Plan a trip to {destination}"),
    }
    with client.stream(
        "POST", base_url.rstrip("/") + "/", json=body,
        headers={"A2A-Version": "1.0", "Accept": "text/event-stream"},
    ) as response:
        response.raise_for_status()
        if not response.headers.get("content-type", "").startswith("text/event-stream"):
            raise ValueError("Expected an SSE response")
        return read_sse_events(response)


def pause_and_resume(client, base_url, destination):
    first = call_rpc(
        client, base_url, "SendMessage", message_params("Plan a trip"), "pause"
    )
    if "error" in first:
        raise RuntimeError(f"Could not start task: {first['error']}")
    paused = first["result"]["task"]
    if paused["status"]["state"] != "TASK_STATE_INPUT_REQUIRED":
        raise ValueError("Expected the task to request input")
    task_id, context_id = paused["id"], paused["contextId"]
    second = call_rpc(
        client, base_url, "SendMessage",
        message_params(destination, task_id=task_id, context_id=context_id), "resume",
    )
    if "error" in second:
        raise RuntimeError(f"Could not resume task: {second['error']}")
    resumed = second["result"]["task"]
    lookup = call_rpc(client, base_url, "GetTask", {"id": task_id}, "get")
    cancel = call_rpc(client, base_url, "CancelTask", {"id": task_id}, "cancel")
    missing = call_rpc(client, base_url, "GetTask", {"id": "missing"}, "missing")
    resend = call_rpc(
        client, base_url, "SendMessage",
        message_params("again", task_id=task_id, context_id=context_id), "resend",
    )
    return {
        "paused": paused, "resumed": resumed, "lookup": lookup,
        "cancel_completed": cancel, "unknown_task": missing, "resend_completed": resend,
    }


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
