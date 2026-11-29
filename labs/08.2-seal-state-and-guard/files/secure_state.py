"""Demonstrate integrity-protected state and loopback HTTP guards."""

import argparse
import base64
import hashlib
import hmac
import json
import re
import time

MAX_STATE_BYTES = 4096
MAX_TTL_SECONDS = 900
DEMO_KEY = b"demonstration-only-not-a-real-secret-key"


def seal_state(key, state, *, now, ttl):
    """Return a short-lived, integrity-protected v1 state token."""
    raise NotImplementedError("TODO: serialize and authenticate state")


def open_state(key, token, *, now):
    """Verify a state token and return its original dictionary."""
    raise NotImplementedError("TODO: authenticate and check expiry before use")


def guard_request(host, origin, port):
    """Return 200, 421 for an invalid Host, or 403 for an invalid Origin."""
    raise NotImplementedError("TODO: compare exact loopback Host and Origin values")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8314)
    args = parser.parse_args()
    now = int(time.time())
    token = seal_state(DEMO_KEY, {"booking": "demo", "party": 4}, now=now, ttl=60)
    print(json.dumps({
        "state": open_state(DEMO_KEY, token, now=now),
        "valid": guard_request(f"127.0.0.1:{args.port}", None, args.port),
        "bad_host": guard_request(f"evil.example:{args.port}", None, args.port),
        "bad_origin": guard_request(
            f"127.0.0.1:{args.port}", "http://evil.example", args.port
        ),
    }, indent=2))


if __name__ == "__main__":
    main()
