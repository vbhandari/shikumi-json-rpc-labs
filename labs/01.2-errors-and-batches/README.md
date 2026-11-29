# Lab 1.2: Errors and batches: predict, then probe

**Module M01 · about 25 min · [Lab index](../../README.md#lab-index)**

**Goal:** Distinguish parse, invalid-request, method-not-found, invalid-params, and application errors. Learn why a batch is not a transaction.

## Steps

1. Copy and inspect the fixtures:

   ```bash
   ~/shikumi-json-rpc-labs/labs/01.2-errors-and-batches/setup.sh
   cd ~/labs/1.2
   cat requests.jsonl
   ```

2. Before probing, fill in the `TODO` values in `answers.json`. The five
   individual lines are, in order, malformed JSON, an invalid request,
   an unknown method, invalid parameters, and a deliberate application
   error. Record each error code and response ID. For the last line, predict
   the number of responses in its batch. A notification has no response.
3. Run the supplied probe against the course's reference dispatcher:

   ```bash
   PYTHONPATH=~/shikumi-json-rpc-labs/app python3 probe.py | jq .
   ```

   Compare the five error responses and the batch with your predictions.
   The JSON-RPC specification permits batch responses in any order; this
   reference dispatcher happens to preserve input order.
4. Check your answers:

   ```bash
   ~/shikumi-json-rpc-labs/bin/shikumi-check lab 1.2
   ```

## Checks

The answer file is compared with the JSON-RPC 2.0 error table. The batch includes a notification, which contributes no response.

## Stretch challenge

Add a valid request next to an invalid request in a batch. Explain why successful members need not be rolled back.

## Cleanup

Run `~/shikumi-json-rpc-labs/labs/01.2-errors-and-batches/cleanup.sh`. Your
answers and fixtures are kept.

## Tested

The fixture probe, starter failure, setup preservation, answer checks and
repeated cleanup passed on Ubuntu 26.04.1 (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
