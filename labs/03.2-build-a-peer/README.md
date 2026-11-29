# Lab 3.2: Build a peer: pending calls, timeouts, cancellation, and EOF

**Module M03 · about 35 min · [Lab index](../../README.md#lab-index)**

**Goal:** Keep concurrent calls pending by ID, resolve out-of-order replies, surface remote errors, and fail everything when the transport closes.

## Steps

1. Copy the starter and implement `JsonRpcPeer` in `jsonrpc_peer.py`:

   ```bash
   ~/shikumi-json-rpc-labs/labs/03.2-build-a-peer/setup.sh
   cd ~/labs/3.2
   ```

   The `send` callback represents your transport. `request` returns an ID
   and a `concurrent.futures.Future`; `receive` resolves the matching
   future and returns `True` for a known ID and `False` for an unknown ID.
2. Make two calls, then deliver their responses in reverse order. Each
   future must receive its own result.
3. Implement `peer.wait(id, future, timeout=...)`; on timeout it must discard
   the ID, notify the remote peer, and raise `TimeoutError`.
4. Map an error response to `RemoteError`, exposing `code` and optional
   `data`, and ignore unknown or late response IDs safely.
5. On cancellation, remove the pending call, fail its future with
   `concurrent.futures.CancelledError`, and send a notification whose params
   contain the ID. `cancel()` returns `True` when it cancels a pending call
   and `False` for an unknown ID. `$/cancelRequest` is a convention used here; JSON-RPC
   2.0 itself does not define cancellation.
6. On EOF, fail every pending future with `ConnectionError` or `EOFError`
   and reject new calls: after `close()`, `request()` raises `ConnectionError`. Expose
   `pending_count` for inspection.
7. Try out-of-order replies:

   ```bash
   python3 - <<'PY'
   from jsonrpc_peer import JsonRpcPeer
   sent = []
   peer = JsonRpcPeer(sent.append)
   first_id, first = peer.request("first")
   second_id, second = peer.request("second")
   peer.receive({"jsonrpc": "2.0", "id": second_id, "result": "two"})
   peer.receive({"jsonrpc": "2.0", "id": first_id, "result": "one"})
   print(first.result(), second.result())
   PY
   ```

8. Run `~/shikumi-json-rpc-labs/bin/shikumi-check lab 3.2`, then compare
   with `solutions/3.2/jsonrpc_peer.py`.

## Stretch challenge

Make a late response arrive after `wait` times out. It must not complete a later call or resurrect the timed-out result.

## Cleanup

Run `~/shikumi-json-rpc-labs/labs/03.2-build-a-peer/cleanup.sh`. Your work
is kept.

## Tested

The out-of-order example, starter failure, setup preservation, behavioral
checks and repeated cleanup passed on Ubuntu 26.04.1 (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
