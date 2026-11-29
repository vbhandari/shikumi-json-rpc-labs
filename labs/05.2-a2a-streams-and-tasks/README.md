# Lab 5.2: A2A streams and task lifecycle

**Module M05 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Read A2A task events over SSE, pause on `INPUT_REQUIRED`, resume the
same task, and inspect task-specific errors.

## Before you start

Complete and check Lab 5.1. Start its loopback trip agent on port 8315, or
keep it running from that lab. This agent is deterministic and stores tasks
only in memory.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/05.2-a2a-streams-and-tasks/setup.sh
cd ~/labs/5.2
```

Setup copies your completed Lab 5.1 `agent_client.py` into this directory,
without overwriting an existing copy. If you later improve that client, update
the copy in `~/labs/5.2` yourself.

## Step 1: Decode a stream

Implement `read_sse_events(response)` in `task_client.py`. Iterate over
`response.iter_lines()`. Accumulate `data:` fields until a blank line ends a
frame, joining multiple data lines with newlines; decode each complete frame
as JSON and return the resulting list. Ignore comments (`:`) and other SSE
fields. Raise `ValueError` if a stream ends with an unfinished data frame, rather than
silently treating it as complete.

Implement `stream_trip(client, base_url, destination)`: send a JSON-RPC
`SendStreamingMessage` with ID `"stream-1"` and the message
`"Plan a trip to <destination>"`. Use `A2A-Version: 1.0` and
`Accept: text/event-stream`; use `client.stream`, check the HTTP status and
content type, and pass the response to `read_sse_events`.

The pinned agent emits a submitted task, a working status, three artifact
updates and a completed status. The event envelopes have the same JSON-RPC
request ID; task IDs and context IDs identify the longer-lived work.

## Step 2: Pause, resume and inspect errors

Implement `pause_and_resume(client, base_url, destination)` using the
Lab 5.1 `call_rpc` and `message_params` functions:

1. Send `"Plan a trip"` and require `result.task.status.state` to be
   `TASK_STATE_INPUT_REQUIRED`. Keep its `id` and `contextId`.
2. Send `destination` with both `taskId` and `contextId` to resume it. Report
   an RPC error instead of pretending it is a task.
3. Call `GetTask` with the original ID, `CancelTask` on that completed task,
   `GetTask` on ID `"missing"`, and `SendMessage` again on the completed
   task.
4. Return a dictionary with `paused` and `resumed` holding the two task
   objects; `lookup`, `cancel_completed`, `unknown_task`, and
   `resend_completed` hold the corresponding whole JSON-RPC envelopes.

Check that the task and context IDs survive the pause. The pinned SDK returns
`-32002`, `-32001`, and `-32004` for the last three error observations,
respectively. These are A2A errors, not the JSON-RPC core error codes.

## Step 3: Run and inspect

```bash
~/.venvs/shikumi-sdk/bin/python task_client.py --destination Rome | jq .
```

Which event produces the final state? Compare the streamed artifact updates
with the artifacts retained on the resumed task. A stream can be interrupted;
do not equate an HTTP connection closing with successful task completion.

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 5.2
```

The checker exercises a real SDK stream, split SSE data lines, a truncated
frame, two different destinations, pause/resume and the task error codes. It
starts and stops its own server.

## Stretch challenge

While a task is waiting for input, call `CancelTask` and then `GetTask`.
Compare that state with cancelling an already completed task.

## Cleanup

Stop the server you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/05.2-a2a-streams-and-tasks/cleanup.sh
```

## Tested

Core commands, starter failure, setup preservation, and solution checks passed
on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4, A2A SDK 1.3.1).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
