"""A deterministic MCP weather server for the stdio lab."""

from mcp.server import MCPServer
from pydantic import BaseModel

server = MCPServer("weather")


class Forecast(BaseModel):
    city: str
    temp_c: float


@server.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


@server.tool()
def get_weather(city: str) -> Forecast:
    """Return a deterministic weather forecast for the requested city."""
    return Forecast(city=city, temp_c=21.5)


if __name__ == "__main__":
    server.run()
