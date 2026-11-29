# Lab 9.2: Conformance, retries and a broken stream

**Module M09 · about 35 min · [Lab index](../../README.md#lab-index)**

**Goal:** Probe a pinned implementation, retry a safe read with bounded
backoff, and recover the actual task state after an interrupted SSE stream.

## Before you start

Complete and check Lab 5.2. Start the shared trip agent from Lab 5.1 on
loopback port 8315. Its tasks are held in memory.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/09.2-conformance-and-resilience/setup.sh
cd ~/labs/9.2
```

Setup copies your completed Lab 5.2 client and its Lab 5.1 helper without
overwriting existing copies.

## Step 1: Probe conformance

Implement `conformance_probes(client, base_url)`. POST each of the following
to the A2A endpoint with `A2A-Version: 1.0` and JSON content type. Raise for
HTTP errors; return each decoded JSON-RPC envelope under the listed key.

| Key | Body |
|---|---|
| `parse_error` | malformed JSON `{bad` |
| `empty_batch` | `[]` |
| `unknown_method` | ID 5, method `no/such` |
| `boolean_id` | ID `true`, `GetTask` for `"missing"` |
| `notification` | `GetTask` for `"missing"` with no `id` |

The pinned SDK returns `-32700`, `-32600`, `-32601`, `-32600`, and `-32001`
respectively, all over HTTP 200. Its response to the no-ID message has
`id: null`: observe this implementation behavior, but remember that the
JSON-RPC 2.0 specification says a server **must not** reply to a notification.
Do not silently treat an HTTP 200 as a successful RPC.

## Step 2: Retry only a safe read

Implement `retry_read(operation, method, *, sleep, jitter, max_attempts)`.
Allow only `method == "GetTask"`; a `SendMessage` retry can duplicate work.
Make at most 1–5 attempts (default 3). Retry `httpx` timeouts/network errors
and HTTP 429, 502, 503 or 504. Do **not** retry other HTTP errors or an
envelope containing a JSON-RPC `error`; surface them as: a JSON-RPC error
envelope raises `RuntimeError`; a missing `result`, or a method other than
`GetTask`, raises `ValueError`; a non-retryable HTTP error is re-raised as its
original `httpx.HTTPStatusError`.

After each retryable failure except the last, sleep for
`min(1.0, 0.1 * 2**attempt * jitter())` seconds, starting at attempt 0.
Jitter must be between 0.5 and 1.5. The injected `sleep` and `jitter`
functions make tests deterministic. Real systems also need deadlines,
Retry-After handling, idempotency design and a retry budget.

## Step 3: Detect and recover an interrupted stream

Implement `stream_first_events(client, base_url, destination, count)`.
Open a real `SendStreamingMessage` SSE response and pass a wrapper exposing
`iter_lines()` to the Lab 5.2 `read_sse_events` function. Stop after `count`
complete data frames and exit the response context, deliberately closing the
connection before the final event. Use the same version/Accept headers and
HTTP/content-type checks as Lab 5.2.

Implement `require_terminal(events)`: the first event identifies the task;
check that subsequent task, status and artifact events refer to the same ID.
Return `{"task_id": ..., "state": ...}` only for a terminal state
(`COMPLETED`, `FAILED`, `CANCELED`, or `REJECTED`). If the stream ends
earlier, raise `IncompleteStreamError(task_id)`. Report RPC errors or
malformed/mismatched events instead of declaring success: raise `ValueError`
when a later event refers to a different task ID than the first event's.

Implement `recover_task(client, base_url, events)`: on a complete stream,
return the task ID/state and `source: "stream"`; on
`IncompleteStreamError`, call `GetTask` using `retry_read` and return its
actual state and `source: "GetTask"`. A recovered task can still be working:
do not fabricate completion.

## Step 4: Run and inspect

```bash
~/.venvs/shikumi-sdk/bin/python resilience.py | jq .
```

Compare the complete and intentionally interrupted paths. How is recovering
the task different from sending the original message again?

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 9.2
```

The checker exercises the real A2A server, actually closes an SSE response
after three frames, queries the task, verifies mismatched task IDs, and
injects transient and permanent failures into the retry policy.

## Stretch challenge

Add deadline-aware polling for a recovered nonterminal task. Preserve the
same task ID and stop when the deadline expires.

## Cleanup

Stop the server you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/09.2-conformance-and-resilience/cleanup.sh
```

## Tested

Documented commands, starter failure, setup/check preservation, and live
recovery checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
