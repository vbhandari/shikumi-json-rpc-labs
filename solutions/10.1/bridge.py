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
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid A2A endpoint") from exc
    if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1"
            or parsed.username is not None or parsed.password is not None
            or port is None or not 1 <= port <= 65535
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment):
        raise ValueError("A2A endpoint must be http://127.0.0.1:<port>")


def validate_destination(destination):
    if not isinstance(destination, str):
        raise ValueError("Destination must be text")
    destination = destination.strip()
    if not destination or len(destination) > 80 or any(ord(char) < 32 for char in destination):
        raise ValueError("Destination must be 1-80 characters without controls")
    return destination


async def agent_rpc(url, method, params):
    validate_agent_url(url)
    request_id = str(uuid.uuid4())
    body = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
        response = await client.post(
            url.rstrip("/") + "/", json=body, headers={"A2A-Version": "1.0"}
        )
        response.raise_for_status()
        envelope = response.json()
    if not isinstance(envelope, dict) or envelope.get("jsonrpc") != "2.0":
        raise ValueError("Invalid A2A response envelope")
    if envelope.get("id") != request_id:
        raise ValueError("A2A response ID did not match the request")
    if "error" in envelope:
        error = envelope["error"]
        if (not isinstance(error, dict) or isinstance(error.get("code"), bool)
                or not isinstance(error.get("code"), int)
                or not isinstance(error.get("message"), str)):
            raise ValueError("Malformed A2A error")
        raise ToolError(f"A2A error {error['code']}: {error['message']}")
    if "result" not in envelope:
        raise ValueError("A2A response is missing result")
    return envelope["result"]


def task_result(task):
    return TripResult(
        task_id=task["id"], context_id=task["contextId"], state=task["status"]["state"],
        plan=[
            part["text"]
            for artifact in task.get("artifacts", [])
            for part in artifact.get("parts", [])
            if "text" in part
        ],
    )


def create_server(url):
    validate_agent_url(url)
    server = MCPServer("trip-bridge")

    @server.tool()
    async def plan_trip(destination: str) -> TripResult:
        """Create a deterministic trip plan via the A2A agent."""
        destination = validate_destination(destination)
        result = await agent_rpc(
            url, "SendMessage", message_params(f"Plan a trip to {destination}")
        )
        task = task_result(result["task"])
        if task.state != "TASK_STATE_COMPLETED":
            raise RuntimeError(f"A2A task is not completed: {task.state}")
        return task

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a2a-url", default="http://127.0.0.1:8315")
    args = parser.parse_args()
    validate_agent_url(args.a2a_url)
    create_server(args.a2a_url).run("stdio")


if __name__ == "__main__":
    main()
