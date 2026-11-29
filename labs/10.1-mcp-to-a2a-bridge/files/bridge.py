"""MCP stdio server that delegates trip planning to an A2A agent."""

import argparse
import uuid
from urllib.parse import urlsplit

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel

from agent_client import message_params


class TripResult(BaseModel):
    task_id: str
    context_id: str
    state: str
    plan: list[str]


def validate_agent_url(url):
    """Require a loopback-only HTTP A2A endpoint."""
    raise NotImplementedError("TODO: validate the loopback agent URL")


def validate_destination(destination):
    """Return a bounded, nonempty destination without control characters."""
    raise NotImplementedError("TODO: validate the destination")


async def agent_rpc(url, method, params):
    """Send an A2A JSON-RPC call and return its result, raising on errors."""
    raise NotImplementedError("TODO: call the A2A agent")


def task_result(task):
    """Convert an A2A task into a TripResult."""
    raise NotImplementedError("TODO: map task status and artifact text")


def create_server(url):
    """Register the plan_trip MCP tool."""
    raise NotImplementedError("TODO: build the MCP server")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a2a-url", default="http://127.0.0.1:8315")
    args = parser.parse_args()
    validate_agent_url(args.a2a_url)
    create_server(args.a2a_url).run("stdio")


if __name__ == "__main__":
    main()
