"""Deterministic MCP server used by the HTTP and integration labs."""

import argparse
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver import Context, Elicit, Resolve
from pydantic import BaseModel, Field

server = MCPServer("weather")


class Forecast(BaseModel):
    city: str
    temp_c: float


class Party(BaseModel):
    size: int = Field(ge=1, le=12)


@server.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


@server.tool()
def get_weather(city: str) -> Forecast:
    """Return a deterministic forecast without calling an external service."""
    return Forecast(city=city, temp_c=21.5)


@server.tool()
async def long_forecast(city: str, ctx: Context) -> str:
    """Return a three-day forecast while reporting progress."""
    for day in range(1, 4):
        await ctx.report_progress(day, 3, f"day {day}")
    return f"{city}: sunny x3"


def ask_party(ctx: Context):
    return Elicit("How many people?", Party)


@server.tool()
def book_table(restaurant: str, party: Annotated[Party, Resolve(ask_party)]) -> str:
    """Ask the client for a party size and book a table."""
    return f"Booked {restaurant} for {party.size}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--http", action="store_true", help="serve Streamable HTTP on loopback")
    parser.add_argument("--port", type=int, default=8314)
    args = parser.parse_args()
    if args.http:
        server.run("streamable-http", host="127.0.0.1", port=args.port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
