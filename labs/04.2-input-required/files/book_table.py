"""Complete a raw MCP input_required round trip over Streamable HTTP."""

import argparse
import json

import httpx


def make_call(request_id, restaurant, input_responses=None, request_state=None):
    """Build a tools/call request with the modern metadata and optional resume fields."""
    raise NotImplementedError("TODO: construct the JSON-RPC request envelope")


def book(url, restaurant, size):
    """Return {'first': first_response, 'second': resumed_response}."""
    raise NotImplementedError("TODO: perform and validate both HTTP requests")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--restaurant", required=True)
    parser.add_argument("--size", required=True, type=int)
    args = parser.parse_args()
    print(json.dumps(book(args.url, args.restaurant, args.size)))


if __name__ == "__main__":
    main()
