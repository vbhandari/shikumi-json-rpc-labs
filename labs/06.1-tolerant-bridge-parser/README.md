# Lab 6.1: One parser for LSP, ACP and Codex transcripts

**Module M06 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Decode byte-counted LSP frames and newline-delimited agent-protocol
messages, then normalize the specific envelope difference in Codex App Server.

## Before you start

Complete Lab 2.1. Python 3.12+ is enough; this lab does not need an SDK or a
running server. The supplied short transcripts are representative teaching
fixtures, not captures from production or a complete protocol test suite.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/06.1-tolerant-bridge-parser/setup.sh
cd ~/labs/6.1
```

Inspect `transcripts.json`. The LSP body contains a non-ASCII character:
`Content-Length` counts **UTF-8 bytes**, not Python characters. The ACP
fixture is newline-delimited JSON-RPC. In the Codex fixture, the JSON-RPC
version marker is omitted. Tolerating that omission is a dialect adapter,
not permission to accept arbitrary malformed JSON-RPC.

## Step 1: Parse frames

Implement `parse_transcript(wire, framing, dialect)` in `bridge_parser.py`.
It receives a complete `bytes` transcript and returns a list of dictionaries.

- For `content-length`, parse one or more headers ending in `\r\n\r\n`;
  header names are case-insensitive. Require exactly one decimal
  `Content-Length` per frame. Read exactly that many bytes as UTF-8 JSON.
  Additional headers are allowed. Reject truncated bodies, malformed
  headers, duplicate lengths, headers longer than `MAX_HEADER_BYTES`, and
  bodies longer than `MAX_FRAME_BYTES`.
- For `ndjson`, parse each nonempty line as one UTF-8 JSON value; reject a
  line larger than `MAX_FRAME_BYTES`.
- Raise `ValueError` for unknown framing, invalid UTF-8 or JSON, or invalid
  messages. Do not silently drop bad frames.

## Step 2: Normalize envelopes

Require each frame to contain one object. For `lsp` and `acp`, require
`"jsonrpc": "2.0"`; for `codex` only, add that marker when absent, and
reject a different value. Preserve IDs and distinguish notifications (no
`id`) from requests (an `id`, even when it is `null`). Require a nonempty
string method for requests, object/array `params` if supplied, and no
`result` or `error` on a request. Responses need an `id` and exactly one of
`result` or `error`. Accept string, number, or null IDs, but not booleans. Reject non-finite
numbers (`NaN`, `Infinity`) as IDs.
Reject unknown dialects. This is a deliberately bounded teaching adapter,
not a full implementation of any of the three protocols.

## Step 3: Run and inspect

```bash
python3 bridge_parser.py --fixture lsp | jq .
python3 bridge_parser.py --fixture acp | jq .
python3 bridge_parser.py --fixture codex | jq .
```

Which LSP message is a notification? What changed in the normalized Codex
messages? Why is counting `len(text)` unsafe for LSP framing?

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 6.1
```

The checker runs all three commands and tests UTF-8 byte lengths, arbitrary
IDs, truncated/oversized frames, duplicate headers and invalid envelopes.

## Stretch challenge

Adapt the parser to receive arbitrary chunks from a stream. Retain incomplete
bytes until the next chunk arrives, and impose an overall buffer limit.

## Cleanup

No background server was started; the cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/06.1-tolerant-bridge-parser/cleanup.sh
```

## Tested

Documented commands, starter failure, setup/check preservation, and solution
checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
