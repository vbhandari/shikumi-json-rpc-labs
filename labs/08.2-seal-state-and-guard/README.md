# Lab 8.2: Seal state and guard Host/Origin

**Module M08 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Protect state against modification, enforce a short lifetime, and
compare explicit loopback Host/Origin checks with the real MCP server.

## Before you start

Complete Labs 4.2 and 8.1. You need the pinned SDK environment. The key in
this lab is public demonstration data, not a credential.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/08.2-seal-state-and-guard/setup.sh
cd ~/labs/8.2
```

## Step 1: Authenticate state

Implement `seal_state(key, state, *, now, ttl)` and
`open_state(key, token, *, now)`. `key` must be at least 32 bytes; `state`
must be a JSON object; `now` is a nonnegative integer Unix timestamp and
`ttl` is an integer from 1 to 900 seconds. Reject booleans as integers.
Limit the serialized envelope to `MAX_STATE_BYTES` and reject invalid JSON
values such as NaN.

Serialize `{"data": state, "iat": now, "exp": now + ttl}` to compact,
sorted JSON. Make a token `v1.<base64url-payload>.<base64url-tag>`, with no
base64 padding. The tag is HMAC-SHA256 of the UTF-8 bytes of
`v1.<base64url-payload>`. On opening, reject bad format, noncanonical
base64url, wrong keys and tampering; authenticate with `hmac.compare_digest`
**before using the decoded state**. Require `iat <= now < exp` and the same
TTL limits. Raise `ValueError` for invalid, expired or oversized state.

HMAC provides integrity and authenticity relative to the key, **not
confidentiality**: anyone holding a token can decode its payload. The token
also remains replayable until it expires. Real deployments need protected,
rotatable keys, appropriate replay controls and, where needed, encryption.
The pinned MCP SDK seals its own `requestState`; this exercise is a separate
teaching implementation, not a replacement for the SDK codec.

## Step 2: Guard loopback requests

Implement `guard_request(host, origin, port)`. A valid port is an integer
from 1 to 65535; raise `ValueError` for any other port (for example `0`). Allow only exact `127.0.0.1:<port>` or
`localhost:<port>` Host values, case-insensitively; return 421 otherwise.
If Origin is present, allow only the corresponding exact `http://` loopback
origins and return 403 otherwise. Missing Origin is allowed for non-browser
clients. Return 200 if both checks pass. Never use suffix or substring
matching: `localhost.evil.example` is not localhost.

These are illustrative checks, not authentication or a complete DNS
rebinding defense. Enforce an appropriate policy on the server, keep it
loopback-bound, and separately authenticate/authorize real requests.

## Step 3: Run and inspect

```bash
~/.venvs/shikumi-sdk/bin/python secure_state.py | jq .
```

Why is a valid Host insufficient if a browser sends an untrusted Origin?
What additional risk remains when a valid token is copied?

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 8.2
```

The checker tries tampering, wrong keys, expiry boundaries, invalid input,
lookalike hosts and origins, then checks the pinned MCP server's real 403
Origin and 421 Host responses on an ephemeral loopback port.

## Stretch challenge

Sketch a bounded, shared replay cache keyed by a random token ID. How do
key rotation and multiple server instances affect the design?

## Cleanup

The checker stops its own server. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/08.2-seal-state-and-guard/cleanup.sh
```

## Tested

Documented commands, starter failure, setup/check preservation, and solution
checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
