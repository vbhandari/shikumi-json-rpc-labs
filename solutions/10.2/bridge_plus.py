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


async def sse_events(response):
    data = []
    async for line in response.aiter_lines():
        if not line:
            if data:
                yield json.loads("\n".join(data))
                data = []
        elif not line.startswith(":"):
            field, separator, value = line.partition(":")
            if field == "data":
                if separator and value.startswith(" "):
                    value = value[1:]
                data.append(value)
    if data:
        raise ToolError("A2A stream ended in an incomplete SSE frame")


async def stream_plan(url, destination, ctx):
    validate_agent_url(url)
    destination = validate_destination(destination)
    request_id = str(uuid.uuid4())
    body = {
        "jsonrpc": "2.0", "id": request_id, "method": "SendStreamingMessage",
        "params": message_params(f"Plan a trip to {destination}"),
    }
    task_id = context_id = state = None
    plan = []
    progress = 0
    async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
        async with client.stream(
            "POST", url.rstrip("/") + "/", json=body,
            headers={"A2A-Version": "1.0", "Accept": "text/event-stream"},
        ) as response:
            response.raise_for_status()
            if not response.headers.get("content-type", "").startswith("text/event-stream"):
                raise ValueError("Expected an A2A SSE response")
            async for event in sse_events(response):
                if event.get("jsonrpc") != "2.0" or event.get("id") != request_id:
                    raise ValueError("A2A stream response ID or version mismatch")
                if "error" in event:
                    error = event["error"]
                    if (not isinstance(error, dict) or isinstance(error.get("code"), bool)
                            or not isinstance(error.get("code"), int)
                            or not isinstance(error.get("message"), str)):
                        raise ValueError("Malformed A2A streaming error")
                    raise ToolError(f"A2A error {error['code']}: {error['message']}")
                result = event["result"]
                if "task" in result:
                    if task_id is not None:
                        raise ValueError("A2A stream repeated the initial task")
                    task = result["task"]
                    task_id, context_id = task["id"], task["contextId"]
                    state = task["status"]["state"]
                    label = "task"
                elif "statusUpdate" in result:
                    item = result["statusUpdate"]
                    if not task_id or item["taskId"] != task_id or item["contextId"] != context_id:
                        raise ValueError("A2A stream changed task or context")
                    state = item["status"]["state"]
                    label = "status"
                elif "artifactUpdate" in result:
                    item = result["artifactUpdate"]
                    if not task_id or item["taskId"] != task_id or item["contextId"] != context_id:
                        raise ValueError("A2A stream changed task or context")
                    plan.extend(
                        part["text"] for part in item["artifact"]["parts"] if "text" in part
                    )
                    label = "artifact"
                else:
                    raise ValueError("Unexpected A2A stream event")
                progress += 1
                await ctx.report_progress(progress, message=label)
                if state == "TASK_STATE_COMPLETED":
                    return TripResult(
                        task_id=task_id, context_id=context_id, state=state, plan=plan
                    )
                if state in {"TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED"}:
                    raise ToolError(f"A2A task ended in {state}")
    raise ToolError("A2A stream ended before task completion")


def create_extended_server(url):
    server = create_server(url)

    @server.tool()
    async def start_trip() -> TripResult:
        """Start a trip and request a destination from the caller."""
        result = await agent_rpc(url, "SendMessage", message_params("Plan a trip"))
        return task_result(result["task"])

    @server.tool()
    async def resume_trip(task_id: str, context_id: str, destination: str) -> TripResult:
        """Resume a trip task with the destination requested by the agent."""
        destination = validate_destination(destination)
        params = message_params(destination, task_id=task_id, context_id=context_id)
        result = await agent_rpc(url, "SendMessage", params)
        return task_result(result["task"])

    @server.tool()
    async def get_trip(task_id: str) -> TripResult:
        """Get the current state of a trip task."""
        return task_result(await agent_rpc(url, "GetTask", {"id": task_id}))

    @server.tool()
    async def cancel_trip(task_id: str) -> TripResult:
        """Cancel a nonterminal trip task."""
        return task_result(await agent_rpc(url, "CancelTask", {"id": task_id}))

    @server.tool()
    async def stream_trip(destination: str, ctx: Context) -> TripResult:
        """Stream a trip, reporting progress as A2A events arrive."""
        return await stream_plan(url, destination, ctx)

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a2a-url", default="http://127.0.0.1:8315")
    args = parser.parse_args()
    validate_agent_url(args.a2a_url)
    create_extended_server(args.a2a_url).run("stdio")


if __name__ == "__main__":
    main()
