# Lab 1.1: Speak JSON-RPC by hand

**Module M01 · about 20 min · [Lab index](../../README.md#lab-index)**

**Goal:** Identify requests, notifications and responses by reading the JSON-RPC 2.0 envelope, not by guessing from the method name.

## Steps

1. Copy the fixtures and inspect each message:

   ```bash
   ~/shikumi-json-rpc-labs/labs/01.1-speak-json-rpc/setup.sh
   cd ~/labs/1.1
   cat messages.jsonl
   ```

2. For every line, label it `request`, `notification`, `success`, or `error` in `answers.json`.
3. For each request, write down the exact `id` a response must echo. Set `respond` to `false` and `response_id` to `null` for messages that require no response.
4. Run `~/shikumi-json-rpc-labs/bin/shikumi-check lab 1.1`.

## Checks

The checker verifies every classification, whether a response is required, and the response ID. An ID of `0` is still an ID; it is not a notification.

## Stretch challenge

Create one request with named `params` and one with positional `params`. Explain why the protocol does not prescribe their schema.

## Cleanup

Run `~/shikumi-json-rpc-labs/labs/01.1-speak-json-rpc/cleanup.sh`.

## Tested

Setup preservation, starter failure, answer checks and repeated cleanup passed
on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
