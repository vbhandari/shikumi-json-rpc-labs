"""Complete a raw MCP input_required round trip over Streamable HTTP."""

import argparse
import json

import httpx

VERSION = "2026-07-28"
HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
    "MCP-Protocol-Version": VERSION,
    "Mcp-Method": "tools/call",
    "Mcp-Name": "book_table",
}


def make_call(request_id, restaurant, input_responses=None, request_state=None):
    params = {
        "name": "book_table",
        "arguments": {"restaurant": restaurant},
        "_meta": {
            "io.modelcontextprotocol/protocolVersion": VERSION,
            "io.modelcontextprotocol/clientCapabilities": {"elicitation": {"form": {}}},
        },
    }
    if input_responses is not None:
        params["inputResponses"] = input_responses
    if request_state is not None:
        params["requestState"] = request_state
    return {"jsonrpc": "2.0", "id": request_id, "method": "tools/call", "params": params}


def book(url, restaurant, size):
    with httpx.Client(timeout=10, trust_env=False) as client:
        response = client.post(url, headers=HEADERS, json=make_call(1, restaurant))
        response.raise_for_status()
        first = response.json()
        if first.get("id") != 1 or "result" not in first:
            raise ValueError(f"unexpected first response: {first!r}")
        result = first["result"]
        requests = result.get("inputRequests", {})
        state = result.get("requestState")
        if result.get("resultType") != "input_required" or len(requests) != 1:
            raise ValueError(f"expected one input request: {result!r}")
        if not isinstance(state, str) or not state:
            raise ValueError("server did not return requestState")
        key, request = next(iter(requests.items()))
        if request.get("method") != "elicitation/create":
            raise ValueError(f"unexpected input request: {request!r}")
        answers = {key: {"action": "accept", "content": {"size": size}}}
        response = client.post(url, headers=HEADERS, json=make_call(2, restaurant, answers, state))
        response.raise_for_status()
        second = response.json()
        if second.get("id") != 2 or second.get("result", {}).get("resultType") != "complete":
            raise ValueError(f"booking did not complete: {second!r}")
        if second["result"].get("isError"):
            raise ValueError(f"booking failed: {second!r}")
        return {"first": first, "second": second}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--restaurant", required=True)
    parser.add_argument("--size", required=True, type=int)
    args = parser.parse_args()
    print(json.dumps(book(args.url, args.restaurant, args.size)))


if __name__ == "__main__":
    main()
