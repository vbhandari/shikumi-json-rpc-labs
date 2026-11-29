"""Propagate W3C trace context to MCP and A2A HTTP calls."""

import argparse
import json
import re
import secrets

import httpx

from agent_client import call_rpc, message_params
from mcp_stdio import modern_request

EXAMPLE_PARENT = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"


def parse_traceparent(value):
    if not isinstance(value, str):
        raise ValueError("traceparent must be a string")
    match = re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})", value)
    if not match:
        raise ValueError("Invalid version-00 traceparent")
    trace_id, span_id, flags = match.groups()
    if int(trace_id, 16) == 0 or int(span_id, 16) == 0:
        raise ValueError("Trace and span IDs must be nonzero")
    return trace_id, span_id, flags


def new_span_id(used):
    while True:
        span_id = secrets.token_hex(8)
        if int(span_id, 16) != 0 and span_id not in used:
            used.add(span_id)
            return span_id


def call_services(mcp_url, a2a_url, parent):
    trace_id, parent_span, flags = parse_traceparent(parent)
    used = {parent_span}
    spans = []
    for name in ("mcp", "a2a"):
        span_id = new_span_id(used)
        spans.append({
            "name": name, "trace_id": trace_id, "span_id": span_id,
            "parent_span_id": parent_span, "flags": flags,
        })

    def trace_header(span):
        return f"00-{span['trace_id']}-{span['span_id']}-{span['flags']}"

    with httpx.Client(timeout=10, trust_env=False) as client:
        response = client.post(
            mcp_url,
            json=modern_request("mcp-1", "tools/call", {
                "name": "add", "arguments": {"a": 20, "b": 22},
            }),
            headers={
                "traceparent": trace_header(spans[0]),
                "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/call",
                "Mcp-Name": "add", "Accept": "application/json, text/event-stream",
            },
        )
        response.raise_for_status()
        envelope = response.json()
        if "error" in envelope:
            raise RuntimeError(f"MCP request failed: {envelope['error']}")
        if envelope["result"].get("isError"):
            raise RuntimeError(f"MCP tool failed: {envelope['result']}")
        total = envelope["result"]["structuredContent"]["result"]
    with httpx.Client(
        timeout=10, trust_env=False, headers={"traceparent": trace_header(spans[1])}
    ) as client:
        envelope = call_rpc(
            client, a2a_url, "SendMessage", message_params("Plan a trip to Rome"), "a2a-1"
        )
        if "error" in envelope:
            raise RuntimeError(f"A2A request failed: {envelope['error']}")
        task = envelope["result"]["task"]
    return {
        "spans": spans, "mcp": {"sum": total},
        "a2a": {"task_id": task["id"], "state": task["status"]["state"]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp-url", default="http://127.0.0.1:8314/mcp")
    parser.add_argument("--a2a-url", default="http://127.0.0.1:8315")
    parser.add_argument("--traceparent", default=EXAMPLE_PARENT)
    args = parser.parse_args()
    print(json.dumps(call_services(args.mcp_url, args.a2a_url, args.traceparent), indent=2))


if __name__ == "__main__":
    main()
