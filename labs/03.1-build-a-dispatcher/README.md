# Lab 3.1: Build a dispatcher and pass the spec suite

**Module M03 · about 35 min · [Lab index](../../README.md#lab-index)**

**Goal:** Implement a JSON-RPC request validator and dispatcher: named and positional parameters, notifications, standard errors, and batches.

## Steps

1. Copy the starter and open `jsonrpc_core.py`:

   ```bash
   ~/shikumi-json-rpc-labs/labs/03.1-build-a-dispatcher/setup.sh
   cd ~/labs/3.1
   ```

2. Implement `Dispatcher.register(name, handler)` and
   `Dispatcher.dispatch(message)` without a third-party dependency. Support
   positional and named parameters, preserve request IDs (including `0`
   and `null`), and return standard error objects for invalid requests,
   missing methods and invalid parameters. A valid notification has no `id`
   and must not receive a response, even if its handler fails.
3. Implement batch handling: omit notification replies, preserve response
   order in this implementation, return no response for an all-notification
   batch, and reject an empty batch.
4. Try a call directly:

   ```bash
   python3 - <<'PY'
   from jsonrpc_core import Dispatcher
   rpc = Dispatcher()
   rpc.register("add", lambda a, b: a + b)
   print(rpc.dispatch({"jsonrpc": "2.0", "method": "add", "params": [20, 22], "id": 0}))
   PY
   ```

5. Run `~/shikumi-json-rpc-labs/bin/shikumi-check lab 3.1`; compare with
   `solutions/3.1/jsonrpc_core.py` only after your implementation passes.

## Stretch challenge

Add a custom application error in the server-defined range and preserve its optional `data` value.

## Cleanup

Run `~/shikumi-json-rpc-labs/labs/03.1-build-a-dispatcher/cleanup.sh`. Your
work is kept.

## Tested

The direct dispatch example, starter failure, setup preservation, behavioral
checks and repeated cleanup passed on Ubuntu 26.04.1 (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
