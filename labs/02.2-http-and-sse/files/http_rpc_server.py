#!/usr/bin/env python3
"""Starter for a loopback-only JSON-RPC-over-HTTP teaching profile."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        raise NotImplementedError("TODO: validate Origin and body, dispatch JSON-RPC, and support /events")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8312)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"LISTENING {server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
