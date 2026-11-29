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
    """Create the MCP adapter's loopback client without environment proxies."""
    return httpx.AsyncClient(
        headers=headers, timeout=timeout or 20, auth=auth, trust_env=False
    )


async def langchain_demo(url, allowed_names, a, b):
    """Discover tools, allowlist them and call add through LangChain."""
    raise NotImplementedError("TODO: adapt and filter LangChain tools")


async def pydantic_demo(url, allowed_names):
    """Run TestModel with an allowlisted MCPToolset and return its tool calls."""
    raise NotImplementedError("TODO: filter the PydanticAI toolset and run TestModel")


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
