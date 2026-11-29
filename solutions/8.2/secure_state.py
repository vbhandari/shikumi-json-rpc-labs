"""Demonstrate integrity-protected state and loopback HTTP guards."""

import argparse
import base64
import binascii
import hashlib
import hmac
import json
import re
import time

MAX_STATE_BYTES = 4096
MAX_TTL_SECONDS = 900
DEMO_KEY = b"demonstration-only-not-a-real-secret-key"


def validate_key_and_time(key, now):
    if not isinstance(key, bytes) or len(key) < 32:
        raise ValueError("Key must be at least 32 bytes")
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        raise ValueError("now must be a nonnegative integer")


def b64encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64decode(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Invalid base64url")
    try:
        data = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
    except binascii.Error as exc:
        raise ValueError("Invalid base64url") from exc
    if b64encode(data) != value:
        raise ValueError("Noncanonical base64url")
    return data


def reject_nonfinite(value):
    raise ValueError(f"Invalid JSON number: {value}")


def seal_state(key, state, *, now, ttl):
    validate_key_and_time(key, now)
    if (isinstance(ttl, bool) or not isinstance(ttl, int)
            or not 1 <= ttl <= MAX_TTL_SECONDS):
        raise ValueError("TTL is out of range")
    if not isinstance(state, dict):
        raise ValueError("State must be an object")
    try:
        payload = json.dumps(
            {"data": state, "iat": now, "exp": now + ttl},
            sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("State must contain valid JSON") from exc
    if len(payload) > MAX_STATE_BYTES:
        raise ValueError("State is too large")
    encoded = b64encode(payload)
    signed = f"v1.{encoded}".encode("ascii")
    tag = hmac.new(key, signed, hashlib.sha256).digest()
    return f"v1.{encoded}.{b64encode(tag)}"


def open_state(key, token, *, now):
    validate_key_and_time(key, now)
    if not isinstance(token, str) or len(token) > 8192:
        raise ValueError("Invalid state token")
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != "v1":
        raise ValueError("Invalid state token")
    encoded, encoded_tag = parts[1:]
    payload = b64decode(encoded)
    tag = b64decode(encoded_tag)
    if len(payload) > MAX_STATE_BYTES:
        raise ValueError("State is too large")
    expected = hmac.new(key, f"v1.{encoded}".encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("State authentication failed")
    try:
        envelope = json.loads(payload.decode("utf-8"), parse_constant=reject_nonfinite)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid state payload") from exc
    if not isinstance(envelope, dict) or set(envelope) != {"data", "iat", "exp"}:
        raise ValueError("Invalid state payload")
    issued, expiry = envelope["iat"], envelope["exp"]
    if (isinstance(issued, bool) or not isinstance(issued, int)
            or isinstance(expiry, bool) or not isinstance(expiry, int)
            or issued < 0 or not 1 <= expiry - issued <= MAX_TTL_SECONDS
            or not issued <= now < expiry or not isinstance(envelope["data"], dict)):
        raise ValueError("Invalid or expired state")
    return envelope["data"]


def guard_request(host, origin, port):
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("Invalid port")
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
    if not isinstance(host, str) or host.lower() not in hosts:
        return 421
    if origin is not None and (not isinstance(origin, str) or origin.lower() not in origins):
        return 403
    return 200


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
