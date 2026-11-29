# Lab 4.2: Progress and the `input_required` round trip

**Module M04 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Drive a real MCP 2026-07-28 tool call through elicitation and a
second request. Inspect progress events separately from the final result.

## Before you start

Complete Lab 4.1 and create the `sdk` virtual environment. The shared
[`weather_server.py`](../../app/weather_server.py) provides `book_table` and
`long_forecast`. It listens on **127.0.0.1 only** and uses no real service.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/04.2-input-required/setup.sh
cd ~/labs/4.2
```

In `book_table.py`, complete the `make_call` and `book` functions. Each HTTP
request is a JSON-RPC `tools/call` with:

- `params.name = "book_table"` and `params.arguments.restaurant`;
- `params._meta` containing `io.modelcontextprotocol/protocolVersion` set to
  `2026-07-28` and `io.modelcontextprotocol/clientCapabilities` containing
  `{"elicitation":{"form":{}}}`;
- HTTP headers `MCP-Protocol-Version: 2026-07-28`,
  `Mcp-Method: tools/call`, `Mcp-Name: book_table`,
  `Content-Type: application/json`, and
  `Accept: application/json, text/event-stream`.

The first reply has `result.resultType = "input_required"`. Read its one
`inputRequests` key and the opaque `requestState`; **do not invent either**.
Send the same tool call again with the returned key inside
`params.inputResponses`, an `accept` action and `{"size": N}` content. Echo
the returned `requestState` in `params.requestState`. Print one JSON object
with the complete first and second JSON-RPC response envelopes under `first`
and `second`.

## Step 1: Run the round trip

Start the server in one terminal:

```bash
~/.venvs/shikumi-sdk/bin/python \
  ~/shikumi-json-rpc-labs/app/weather_server.py --http --port 8314
```

In another terminal:

```bash
cd ~/labs/4.2
~/.venvs/shikumi-sdk/bin/python book_table.py \
  --url http://127.0.0.1:8314/mcp --restaurant Nopa --size 4 | jq .
```

Find the `elicitation/create` request and its schema in `first`, then the
booking result in `second`. The state is opaque, not a JSON-RPC ID and not a
user credential. The SDK seals it to detect tampering. It must still be
treated as untrusted input when returned by a client.

## Step 2: Observe progress

Request a progress stream from the same server:

```bash
curl -sS -N http://127.0.0.1:8314/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2026-07-28' \
  -H 'Mcp-Method: tools/call' -H 'Mcp-Name: long_forecast' \
  --data '{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"long_forecast","arguments":{"city":"Austin"},"_meta":{"progressToken":"demo","io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}'
```

Look for `notifications/progress` messages and the final `tools/call` result
in separate SSE `data:` events. JSON-RPC does not itself define SSE.

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 4.2
```

The checker starts a separate server on an ephemeral loopback port. It runs
your client twice with different restaurant names and party sizes, validates
both wire responses and verifies that a tampered state is rejected.

## Stretch challenge

What happens if the user declines elicitation, or the requested size is outside
the server's 1–12 schema? Do not silently book a table in either case.

## Cleanup

Stop the server you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/04.2-input-required/cleanup.sh
```

## Tested

Core commands, starter failure, setup, and solution checks passed on an Ubuntu
26.04.1 host (x86-64, Python 3.14.4, MCP SDK 2.3.0).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
