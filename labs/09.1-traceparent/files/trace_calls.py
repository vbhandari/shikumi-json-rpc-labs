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
    """Return (trace_id, parent_span_id, flags) for a valid version-00 header."""
    raise NotImplementedError("TODO: validate a W3C traceparent")


def call_services(mcp_url, a2a_url, parent):
    """Call both services with distinct child span IDs and return a report."""
    raise NotImplementedError("TODO: propagate child trace headers to MCP and A2A")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp-url", default="http://127.0.0.1:8314/mcp")
    parser.add_argument("--a2a-url", default="http://127.0.0.1:8315")
    parser.add_argument("--traceparent", default=EXAMPLE_PARENT)
    args = parser.parse_args()
    print(json.dumps(call_services(args.mcp_url, args.a2a_url, args.traceparent), indent=2))


if __name__ == "__main__":
    main()
