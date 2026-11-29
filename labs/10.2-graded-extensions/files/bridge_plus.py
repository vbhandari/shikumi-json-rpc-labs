"""Extend the MCP-to-A2A bridge with lifecycle and streaming tools."""

import argparse
import json
import uuid

import httpx
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

from agent_client import message_params
from bridge import (
    TripResult,
    agent_rpc,
    create_server,
    task_result,
    validate_agent_url,
    validate_destination,
)


async def stream_plan(url, destination, ctx):
    """Translate a live A2A SSE stream into MCP progress and a TripResult."""
    raise NotImplementedError("TODO: stream A2A events and report MCP progress")


def create_extended_server(url):
    """Add start, resume, get, cancel and stream tools to the Lab 10.1 bridge."""
    raise NotImplementedError("TODO: register the lifecycle and streaming tools")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a2a-url", default="http://127.0.0.1:8315")
    args = parser.parse_args()
    validate_agent_url(args.a2a_url)
    create_extended_server(args.a2a_url).run("stdio")


if __name__ == "__main__":
    main()
