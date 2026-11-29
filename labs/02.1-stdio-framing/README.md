# Lab 2.1: NDJSON vs Content-Length, and the stray `print()`

**Module M02 · about 25 min · [Lab index](../../README.md#lab-index)**

**Goal:** Compare newline-delimited JSON with `Content-Length` framing, and see why one debug print on stdout corrupts a stdio protocol.

## Steps

1. Copy the starter:

   ```bash
   ~/shikumi-json-rpc-labs/labs/02.1-stdio-framing/setup.sh
   cd ~/labs/2.1
   ```

   Implement the two loops in `stdio_server.py`. In this small teaching
   profile, each valid request has an `id` and receives a JSON-RPC response
   with the same `id` and its `params` as `result`. NDJSON uses one JSON
   object per line. Content-Length uses a `Content-Length: N\r\n\r\n`
   header followed by exactly N UTF-8 bytes. Handle multiple messages and
   flush each response. Keep diagnostics off stdout.

2. Send an NDJSON request:

   ```bash
   printf '%s\n' '{"jsonrpc":"2.0","method":"echo","params":{"value":"hello"},"id":1}' \
     | python3 stdio_server.py --framing ndjson
   ```

3. Send a byte-counted request in the other framing:

   ```bash
   python3 -c 'import json,sys; b=json.dumps({"jsonrpc":"2.0","method":"echo","params":{"text":"café"},"id":2},ensure_ascii=False).encode("utf-8"); sys.stdout.buffer.write(f"Content-Length: {len(b)}\r\n\r\n".encode()+b)' \
     | python3 stdio_server.py --framing content-length
   ```

   The returned header's length counts bytes, not Python characters.
4. Run `~/shikumi-json-rpc-labs/bin/wiretap --log wire.log -- python3
   stdio_server.py --framing ndjson`, paste the request from Step 2, wait
   for the reply, then close stdin with Ctrl-D. Inspect `wire.log`. Try a
   debug `print()` on stdout: it corrupts the wire. Remove it or print to
   stderr instead.
5. Run `~/shikumi-json-rpc-labs/bin/shikumi-check lab 2.1`. The checker
   starts an independent client; a self-reported `--self-test` is not enough.

The two framings are different transport conventions; neither is mandated by JSON-RPC itself.

## Stretch challenge

Send a payload containing a non-ASCII character. Confirm the Content-Length is its UTF-8 byte length.

## Cleanup

Run `~/shikumi-json-rpc-labs/labs/02.1-stdio-framing/cleanup.sh`. Your work
and wire log are kept.

## Tested

NDJSON, UTF-8 Content-Length, wiretap, starter failure, setup preservation,
checks and repeated cleanup passed on Ubuntu 26.04.1 (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
