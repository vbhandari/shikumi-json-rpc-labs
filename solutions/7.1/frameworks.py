"""Use MCP tools through LangChain and PydanticAI without an API key."""

import argparse
import asyncio
import json
import os

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

import httpx
from langchain_mcp_adapters.client import MultiServerMCPClient
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.messages import ToolCallPart, ToolReturnPart
from pydantic_ai.models.test import TestModel
from pydantic_ai.toolsets import FilteredToolset


def direct_http_client(headers=None, timeout=None, auth=None):
    return httpx.AsyncClient(
        headers=headers, timeout=timeout or 20, auth=auth, trust_env=False
    )


async def langchain_demo(url, allowed_names, a, b):
    if "add" not in allowed_names:
        raise ValueError("The add tool is not allowed")
    client = MultiServerMCPClient({
        "weather": {
            "transport": "streamable_http", "url": url,
            "httpx_client_factory": direct_http_client, "timeout": 20,
        }
    })
    discovered = await client.get_tools(server_name="weather")
    allowed = {tool.name: tool for tool in discovered if tool.name in allowed_names}
    if "add" not in allowed:
        raise ValueError("The server did not advertise add")
    content = await allowed["add"].ainvoke({"a": a, "b": b})
    text = next(part["text"] for part in content if part.get("type") == "text")
    return {
        "discovered": sorted(tool.name for tool in discovered),
        "exposed": sorted(allowed),
        "sum": int(text),
    }


async def pydantic_demo(url, allowed_names):
    if not allowed_names:
        raise ValueError("At least one tool must be allowed")
    async with httpx.AsyncClient(timeout=20, trust_env=False) as http_client:
        source = MCPToolset(url, http_client=http_client)
        filtered = FilteredToolset(source, lambda _ctx, tool: tool.name in allowed_names)
        agent = Agent(TestModel(call_tools="all"), toolsets=[filtered])
        result = await agent.run("Use the available tools.")
        calls = [
            {"name": part.tool_name, "args": part.args_as_dict()}
            for message in result.all_messages()
            for part in message.parts
            if isinstance(part, ToolCallPart)
        ]
        returns = [
            {"name": part.tool_name, "value": part.content}
            for message in result.all_messages()
            for part in message.parts
            if isinstance(part, ToolReturnPart)
        ]
    return {"calls": calls, "returns": returns, "output": result.output}


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8314/mcp")
    args = parser.parse_args()
    allowed = {"add"}
    report = {
        "langchain": await langchain_demo(args.url, allowed, 20, 22),
        "pydantic": await pydantic_demo(args.url, allowed),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
