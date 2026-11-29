# Lab 10.2: Capstone graded extensions

**Module M10 · about 60 min · [Lab index](../../README.md#lab-index)**

**Goal:** Extend your MCP-to-A2A bridge with task lifecycle operations,
cancelation, streamed artifacts and MCP progress. The checker is the rubric.

## Before you start

Complete and check Labs 10.1 and 9.2. Start the shared trip agent from
Lab 10.1 on loopback. Keep the two protocol versions pinned.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/10.2-graded-extensions/setup.sh
cd ~/labs/10.2
```

Setup copies your completed `bridge.py` and `agent_client.py` from Lab 10.1
without overwriting existing copies. The new `bridge_plus.py` imports their
helpers; if you change the earlier files later, update these copies yourself.

## Step 1: Task lifecycle (40%)

Implement `create_extended_server(url)` by calling `create_server(url)` from
Lab 10.1 and registering these async MCP tools, all returning `TripResult`:

| Tool | A2A operation |
|---|---|
| `start_trip()` | Send `"Plan a trip"` and return the input-required task |
| `resume_trip(task_id, context_id, destination)` | Validate the destination and send it with both IDs |
| `get_trip(task_id)` | `GetTask` |
| `cancel_trip(task_id)` | `CancelTask` |

Use the existing `agent_rpc`, `message_params` and `task_result` helpers.
Preserve task and context IDs and surface A2A errors as MCP tool errors.
Cancelling a completed task must not be reported as success.

## Step 2: Streaming and progress (40%)

Implement `stream_plan(url, destination, ctx)`, and register an MCP
`stream_trip(destination: str, ctx: Context) -> TripResult` tool that calls
it. Validate the endpoint and destination. Send `SendStreamingMessage` to
the A2A agent using an async HTTP client with a timeout and
`trust_env=False`. Decode complete SSE data frames, including multiline data.
Check the HTTP status, content type, JSON-RPC version and response ID.

The first task event provides the task and context IDs; every later status
and artifact update must match both. Collect artifact text. For each event,
call `await ctx.report_progress(...)` with an increasing count and a short
event label. return `TripResult` only on `TASK_STATE_COMPLETED`; raise for an
RPC error, a failed/canceled/rejected task, an incomplete frame or a stream
that ends before completion. The error message for a stream that ends before
completion must contain the words `before task completion` — the reference
solution raises `ToolError("A2A stream ended before task completion")`.
For expected downstream failures use the SDK's
`ToolError` so the MCP caller receives a useful error message. Do not equate
an HTTP stream closing with task completion.

## Step 3: Run and inspect

```bash
~/shikumi-json-rpc-labs/bin/wiretap --log extensions.log -- \
  ~/.venvs/shikumi-sdk/bin/python bridge_plus.py --a2a-url http://127.0.0.1:8315
```

Paste this line into the running wiretap, wait for the final response, and
then close stdin with Ctrl-D:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"stream_trip","arguments":{"destination":"Oslo"},"_meta":{"progressToken":"demo","io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
```

Inspect the MCP progress notifications and final structured result. The
bridge maps A2A `INPUT_REQUIRED` into explicit lifecycle tools here; it does
not claim to implement MCP's own `input_required` elicitation flow.

## Rubric and checks (20% errors and safety)

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 10.2
```

The checker drives a real MCP client/bridge/A2A agent: it verifies pause and
resume, lookup, cancellation of a waiting task, the completed-task and
missing-task errors, streamed results and progress. A separate fake agent
closes a stream after the first event; the bridge must surface an error.
Invalid destinations must be rejected.

## Stretch challenge

Add a deadline and cancellation propagation for a running stream. Explain
what can happen if the client disconnects after the agent has performed an
irreversible side effect.

## Cleanup

Stop the agent you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/10.2-graded-extensions/cleanup.sh
```

## Tested

Interactive wiretap commands, starter failure, setup/check preservation, and
live rubric checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
