# Lab 9.1: One trace across MCP and A2A

**Module M09 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Validate an incoming W3C `traceparent`, create two child span IDs,
and carry one trace across actual MCP and A2A HTTP requests.

## Before you start

Complete and check Labs 4.3 and 5.1. You need the SDK environment and both
shared servers. In separate terminals:

```bash
~/.venvs/shikumi-sdk/bin/python \
  ~/shikumi-json-rpc-labs/app/weather_server.py --http --port 8314
~/.venvs/shikumi-sdk/bin/python \
  ~/shikumi-json-rpc-labs/app/trip_agent.py --port 8315
```

Both bind to loopback. If a port is occupied, choose a free port and pass it
to the command in Step 3.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/09.1-traceparent/setup.sh
cd ~/labs/9.1
```

Setup copies your Lab 5.1 client and the supplied MCP request helper without
overwriting existing copies.

## Step 1: Validate trace context

Implement `parse_traceparent(value)` for the version-`00` form
`00-<32 lowercase hex trace ID>-<16 lowercase hex parent span ID>-<2 lowercase
hex flags>`. Both IDs must be nonzero. Reject non-strings, uppercase, extra
fields, unsupported versions and malformed values with `ValueError`.
Return `(trace_id, parent_span_id, flags)`.

## Step 2: Propagate it

Implement `call_services(mcp_url, a2a_url, parent)`:

1. Validate the incoming header. Make two different, nonzero 8-byte random
   span IDs, neither equal to the parent span ID. Keep the same trace ID and
   flags; each child's recorded `parent_span_id` is the incoming span.
2. Send MCP `tools/call` for `add(20, 22)` using `modern_request`, required
   version and routing headers, and `traceparent` containing the MCP child.
   Check HTTP and JSON-RPC/tool errors.
3. Use your Lab 5.1 `call_rpc` and `message_params` to send A2A
   `SendMessage` for `"Plan a trip to Rome"` with a separate client whose
   `traceparent` header contains the A2A child. Check the JSON-RPC error.
4. Return `{"spans": [...] , "mcp": {"sum": 42}, "a2a": {"task_id": ...,
   "state": ...}}`. Each span has `name` (`mcp` then `a2a`), `trace_id`,
   `span_id`, `parent_span_id`, and `flags`. Use loopback HTTP clients with
   short timeouts and `trust_env=False`.

These are illustrative span records and propagated headers, not automatic
OpenTelemetry instrumentation. The SDK servers do not export spans here.
In production, use an OpenTelemetry SDK/exporter and follow your current
semantic conventions; avoid putting prompts, secrets or personal data in
trace attributes.

## Step 3: Run and inspect

```bash
~/.venvs/shikumi-sdk/bin/python trace_calls.py | jq .
```

Find the common trace ID, two distinct span IDs, and their shared parent.
The JSON-RPC request IDs and the A2A task ID serve different purposes from
trace identifiers.

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 9.1
```

The checker starts both real servers behind observing loopback proxies and
verifies the actual outgoing HTTP headers as well as both protocol results.
It also tests invalid context headers.

## Stretch challenge

Record a third child span for a retry. Why should each attempt have a
distinct span ID while retaining the same trace ID?

## Cleanup

Stop both servers you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/09.1-traceparent/cleanup.sh
```

## Tested

Documented commands, starter failure, setup/check preservation, and live
propagation checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
