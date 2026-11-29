"""MCP stdio server: complete the model and register the two tools."""

from mcp.server import MCPServer
from pydantic import BaseModel

server = MCPServer("weather")


class Forecast(BaseModel):
    # TODO: add city: str and temp_c: float
    pass


# TODO: register this function as an MCP tool.
def add(a: int, b: int) -> int:
    """Add two integers."""
    raise NotImplementedError("TODO: return the sum")


# TODO: register this function as an MCP tool.
def get_weather(city: str) -> Forecast:
    """Return a deterministic weather forecast for the requested city."""
    raise NotImplementedError("TODO: return a Forecast with temp_c=21.5")


if __name__ == "__main__":
    server.run()
