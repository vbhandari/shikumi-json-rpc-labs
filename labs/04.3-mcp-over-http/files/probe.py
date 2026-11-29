"""Probe MCP Streamable HTTP and the modern and legacy stdio eras."""

import argparse
import json

import httpx

from mcp_stdio import StdioServer, modern_request

VERSION = "2026-07-28"


def observation(response):
    content_type = response.headers.get("content-type", "")
    if not response.content:
        body = None
    elif "application/json" in content_type:
        body = response.json()
    else:
        body = response.text
    return {"status": response.status_code, "body": body}


def http_probes(url):
    """Return the nine HTTP observations named in the lab README."""
    raise NotImplementedError("TODO: send the HTTP probes and retain their status and body")


def era_probes(server_path):
    """Return the five whole stdio responses named in the lab README."""
    raise NotImplementedError("TODO: probe modern and legacy eras on separate connections")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--server", required=True)
    args = parser.parse_args()
    print(json.dumps({"http": http_probes(args.url), "stdio": era_probes(args.server)}))


if __name__ == "__main__":
    main()
