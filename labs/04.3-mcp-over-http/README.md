# Lab 4.3: Streamable HTTP probes and a dual-era client

**Module M04 · about 35 min · [Lab index](../../README.md#lab-index)**

**Goal:** Compare HTTP status with JSON-RPC error codes, check MCP routing
headers, and discover why a legacy and a modern stdio session need separate
connections.

## Before you start

Complete Labs 4.1 and 4.2. The pinned SDK environment and the shared
[`weather_server.py`](../../app/weather_server.py) are required.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/04.3-mcp-over-http/setup.sh
cd ~/labs/4.3
```

`mcp_stdio.py` is a supplied transport helper. In `probe.py`, implement
`http_probes(url)` and `era_probes(server_path)`. Each HTTP observation must
be a dictionary with `status` and `body`, where `body` is parsed JSON, plain
text, or `None` for an empty response.

## Step 1: Probe HTTP

Use the modern version `2026-07-28` and `params._meta` from Lab 4.2. Make
these observations and return them under the listed keys:

| Key | Request |
|---|---|
| `discover` | `server/discover`, matching `Mcp-Method` |
| `add` | `tools/call` for `add` with `a=20`, `b=22`, matching method and name headers |
| `missing_method` | `tools/list` with no `Mcp-Method` header |
| `wrong_name` | `tools/call` for `add` with a different `Mcp-Name` header |
| `notification` | `notifications/cancelled`, no JSON-RPC `id` |
| `batch` | a JSON array containing a `tools/list` request |
| `invalid_json` | malformed JSON text |
| `bad_origin` | `tools/list` with `Origin: http://evil.example` |
| `get` | HTTP GET on `/mcp` |

Use `Accept: application/json, text/event-stream`; for POSTs send
`Content-Type: application/json` and `MCP-Protocol-Version: 2026-07-28`.
Send the matching `Mcp-Method` on all POST probes except `missing_method`.
The starter imports `modern_request()` and provides `observation()`; write a
small POST helper to set the required headers. Use a short timeout and turn
off environment proxy discovery for these loopback requests.

## Step 2: Probe two stdio eras

In `era_probes`, start the supplied server **twice**, with one
`StdioServer(server_path)` per connection:

1. On the first connection send modern `server/discover`, then modern `ping`,
   then legacy `initialize`. Return the latter two whole response envelopes
   under `modern_ping` and `modern_initialize`.
2. On the second connection send `initialize` with
   `protocolVersion: "2025-11-25"`, `capabilities: {}`, and
   `clientInfo: {"name":"lab","version":"1"}`. Send the
   `notifications/initialized` notification, then `ping` and `tools/list`.
   Return the three response envelopes under `legacy_initialize`,
   `legacy_ping`, and `legacy_tools`.
3. Close each server with `close()` even when a request fails.

Modern `ping` is not present; legacy `ping` succeeds. The SDK locks the era
to the connection's first message, so a legacy `initialize` on the modern
connection is rejected. This is behavior of the pinned SDK, not a generic
JSON-RPC rule.

## Step 3: Run and inspect

Start the shared server in one terminal:

```bash
~/.venvs/shikumi-sdk/bin/python \
  ~/shikumi-json-rpc-labs/app/weather_server.py --http --port 8314
```

In another terminal:

```bash
cd ~/labs/4.3
~/.venvs/shikumi-sdk/bin/python probe.py \
  --url http://127.0.0.1:8314/mcp \
  --server ~/shikumi-json-rpc-labs/app/weather_server.py | jq .
```

Why is a notification's HTTP acknowledgment not a JSON-RPC response? Compare
the HTTP status and JSON-RPC error code for `missing_method`. The pinned
dual-era SDK returns `400` / `-32600` for GET without a legacy session ID;
do not generalize this observation into a universal HTTP rule.

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 4.3
```

The checker launches its own HTTP and stdio servers and checks all nine
observations and both eras against the actual pinned SDK.

## Stretch challenge

Send a legacy protocol-version HTTP header with a modern `_meta` envelope.
Record what this SDK does and compare it with the protocol requirements.

## Cleanup

Stop your HTTP server with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/04.3-mcp-over-http/cleanup.sh
```

## Tested

Core commands, starter failure, setup preservation, and solution checks passed
on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4, MCP SDK 2.3.0).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
