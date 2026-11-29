"""Discover an A2A agent and send JSON-RPC requests."""

import argparse
import json
import uuid

import httpx


def fetch_card(client, base_url):
    """Fetch and return the Agent Card as a dictionary."""
    raise NotImplementedError("TODO: GET the well-known Agent Card")


def message_params(text, *, task_id=None, context_id=None):
    """Build SendMessage params with a fresh messageId and optional task/context."""
    raise NotImplementedError("TODO: build the A2A user message")


def call_rpc(client, base_url, method, params, request_id, *, version="1.0"):
    """POST one JSON-RPC request and return its parsed response envelope."""
    raise NotImplementedError("TODO: send the JSON-RPC envelope")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8315")
    args = parser.parse_args()
    with httpx.Client(timeout=10, trust_env=False) as client:
        card = fetch_card(client, args.url)
        send = call_rpc(
            client, args.url, "SendMessage", message_params("Plan a trip to Kyoto"), "send-1"
        )
        task_id = send["result"]["task"]["id"]
        lookup = call_rpc(client, args.url, "GetTask", {"id": task_id}, "get-1")
        no_version = call_rpc(
            client, args.url, "GetTask", {"id": task_id}, "no-version", version=None
        )
        old_method = call_rpc(
            client, args.url, "message/send", message_params("Plan a trip to Kyoto"), "old"
        )
    print(json.dumps({"card": card, "send": send, "lookup": lookup,
                      "no_version": no_version, "old_method": old_method}, indent=2))


if __name__ == "__main__":
    main()
