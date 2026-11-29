# Lab 10.1: Build an MCP-to-A2A bridge

**Module M10 · about 60 min · [Lab index](../../README.md#lab-index)**

**Goal:** Publish an MCP tool over stdio that calls a real A2A agent over
loopback HTTP and returns the resulting task artifacts.

## Before you start

Complete Labs 4.1, 5.1 and 9.2. The SDK environment is required. Start the
shared deterministic trip agent in a separate terminal:

```bash
~/.venvs/shikumi-sdk/bin/python \
  ~/shikumi-json-rpc-labs/app/trip_agent.py --port 8315
```

No hosted model is used. The bridge and agent are educational programs, not
production gateways; the agent performs no real bookings.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/10.1-mcp-to-a2a-bridge/setup.sh
cd ~/labs/10.1
```

Setup copies your completed Lab 5.1 message helper without overwriting an
existing copy.

## Step 1: Validate input and endpoint

In `bridge.py`, implement `validate_agent_url`: accept only
`http://127.0.0.1:<port>` with a valid explicit port and optional `/`.
Reject userinfo, paths, query strings, fragments, other hosts and HTTPS.
This intentionally narrow policy avoids making an untrusted tool argument
into an arbitrary network request.

Implement `validate_destination`: strip whitespace, require 1–80 characters
and reject control characters. Return the validated text or raise `ValueError`.

## Step 2: Call A2A and map the result

Implement `agent_rpc(url, method, params)` with an async `httpx.AsyncClient`,
a timeout, `trust_env=False`, `A2A-Version: 1.0`, a fresh JSON-RPC ID and
HTTP error checking. Verify that the returned `jsonrpc` and `id` match the
request. Convert a well-formed downstream RPC error into the SDK's `ToolError`
with its code and message (not arbitrary error data), so the MCP caller sees
an explicit error. Raise on missing `result` or malformed responses; return
only `result`. Do not retry a potentially mutating `SendMessage`.

Implement `task_result(task)` to build the supplied `TripResult` model from
the task's ID, context ID, state, and text parts of its artifacts.

## Step 3: Publish the MCP tool

Implement `create_server(url)`: validate the configured endpoint and create
an `MCPServer` with an async `plan_trip(destination: str) -> TripResult`
tool. Validate the destination, send A2A `SendMessage` using your Lab 5.1
`message_params`, map `result.task`, and return it only if its state is
`TASK_STATE_COMPLETED`. Fail explicitly for downstream or tool errors.
Return the server; the supplied `main` runs it over stdio.

## Step 4: Drive it on the wire

```bash
~/shikumi-json-rpc-labs/bin/wiretap --log bridge.log -- \
  ~/.venvs/shikumi-sdk/bin/python bridge.py --a2a-url http://127.0.0.1:8315
```

Paste this line into the running wiretap, wait for the response, and then
close stdin with Ctrl-D:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"plan_trip","arguments":{"destination":"Kyoto"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
```

Inspect the MCP structured result and `bridge.log`. The MCP request ID, A2A
JSON-RPC ID, A2A task ID and context ID are distinct. The log can contain
request data: do not use real secrets.

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 10.1
```

The checker discovers the tool over real MCP stdio, sends two destinations,
looks up their actual A2A tasks, rejects invalid inputs and unsafe endpoints,
and verifies that an unavailable agent becomes an MCP tool error.

## Stretch challenge

Which controls would you need before allowing remote agent URLs? Consider
service identity, authentication, authorization, DNS, redirects and egress.

## Cleanup

Stop the agent you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/10.1-mcp-to-a2a-bridge/cleanup.sh
```

## Tested

Interactive wiretap commands, starter failure, setup/check preservation, and
live bridge checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
