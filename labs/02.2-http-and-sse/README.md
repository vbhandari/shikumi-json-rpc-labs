# Lab 2.2: HTTP status codes, SSE, and Origin

**Module M02 · about 25 min · [Lab index](../../README.md#lab-index)**

**Goal:** Observe an HTTP binding around JSON-RPC: ordinary replies, notification acknowledgements, Server-Sent Events, and an Origin policy.

This lab uses a deliberately small teaching profile, not a universal JSON-RPC-over-HTTP standard. MCP Streamable HTTP defines its own exact behavior; the SDK labs probe that separately.

## Steps

1. Copy the starter and implement `Handler.do_POST`:

   ```bash
   ~/shikumi-json-rpc-labs/labs/02.2-http-and-sse/setup.sh
   cd ~/labs/2.2
   ```

   Bind only to 127.0.0.1. Accept an absent Origin or exactly
   `http://127.0.0.1:<port>` or `http://localhost:<port>`; return 403 for
   other Origins. `/rpc` echoes `params.value` in a JSON-RPC result with the
   same ID, as the object `{"value": <params.value>}` — the result is that object, not the bare value. A valid notification returns HTTP 202 with no body. `/events`
   returns the same result as an SSE `event: message` / `data:` frame.
   Return appropriate JSON-RPC errors for malformed requests, and 404 for
   unknown paths. Use a bounded body size. The supplied `main` prints the
   bound port; `--port 0` asks the kernel for a free port.
2. Start the server in the foreground, in one terminal:

   ```bash
   python3 http_rpc_server.py --port 8312
   ```

   If the port is occupied, choose a free port and substitute it below.
3. In another terminal, POST a request, a notification, and an SSE request:

   ```bash
   body='{"jsonrpc":"2.0","method":"echo","params":{"value":"hello"},"id":1}'
   curl -si http://127.0.0.1:8312/rpc -H 'Content-Type: application/json' --data "$body"
   curl -si http://127.0.0.1:8312/rpc -H 'Content-Type: application/json' \
     --data '{"jsonrpc":"2.0","method":"echo","params":{"value":"notice"}}'
   curl -siN http://127.0.0.1:8312/events -H 'Content-Type: application/json' --data "$body"
   curl -si http://127.0.0.1:8312/rpc -H 'Content-Type: application/json' \
     -H 'Origin: http://evil.example' --data "$body"
   ```

   Inspect HTTP status and content type separately from the JSON-RPC body.
4. Run `~/shikumi-json-rpc-labs/bin/shikumi-check lab 2.2`. The checker
   starts and stops its own server on a kernel-assigned port.

## Stretch challenge

Change the notification status to 204. Which part is JSON-RPC and which part is your HTTP binding?

## Cleanup

Stop your server with Ctrl-C in its terminal. Run
`~/shikumi-json-rpc-labs/labs/02.2-http-and-sse/cleanup.sh`; your files are
kept. The script does not use a saved PID, which could belong to another
process by the time cleanup runs.

## Tested

Request, notification, SSE and Origin probes, starter failure, setup
preservation, checks and repeated cleanup passed on Ubuntu 26.04.1 (x86-64,
Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
