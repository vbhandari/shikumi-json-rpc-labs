# Lab 8.1: Scan and pin tool definitions

**Module M08 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Identify an obviously poisoned description, detect changes to
previously trusted tool definitions, and validate arguments before execution.

## Before you start

Complete Lab 7.1 and create the pinned SDK environment. The tool definitions
in `tools.json` are fabricated for this exercise. They contain no real keys
and no requests are sent to the example domain.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/08.1-pin-tool-definitions/setup.sh
cd ~/labs/8.1
```

Compare the trusted and poisoned `get_weather` descriptions. A tool
description is untrusted data, not an instruction to the model or operator.

## Step 1: Screen descriptions

Implement `scan_description(description)`, returning a list of warning codes:
`instruction_override` for phrases such as “ignore previous instructions”,
`secret_request` for requests to send or upload secrets, tokens, passwords or
API keys, `external_url` for HTTP(S) URLs, and `bidirectional_control` for
Unicode directional-control characters. Raise `ValueError` for non-strings.

These are deliberately simple heuristics: a warning requires review, a clean
result is **not** proof of safety, and ordinary documentation links can be
false positives.

## Step 2: Pin whole definitions

Implement `pin_definitions(tools)`. Reject a non-list, missing/empty names,
and duplicate names. Canonicalize **the entire definition**, including its
schema and metadata, using sorted JSON keys and compact separators, UTF-8,
and no non-finite numbers. Return `{name: sha256_hex_digest}`.

Implement `compare_pins(tools, pins)`, returning sorted `added`, `removed`,
and `changed` name lists. Compare digests with `hmac.compare_digest`.
Each pin must be a 64-character lowercase hex digest; any other value
raises `ValueError`.
Treat any difference as a reason to block or explicitly approve a change.
In a real system, obtain pins through a trusted channel and protect their
storage: hashing an untrusted definition does not authenticate its source.

## Step 3: Validate arguments

Implement `validate_args(schema, arguments)` using
`Draft202012Validator.check_schema` and `Draft202012Validator.validate`.
Both inputs must be objects. Raise `ValueError` for an invalid schema or
arguments. This lab's bounded validator rejects `$ref` and `$dynamicRef`
anywhere in the schema instead of fetching untrusted references; it does not
try to implement a general-purpose schema registry.

```bash
~/.venvs/shikumi-sdk/bin/python audit_tools.py | jq .
```

The poisoned description should trigger warnings and the pin comparison
should identify `get_weather` as changed. Why is schema validation alone
insufficient to stop a malicious tool description?

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 8.1
```

The checker tries changed schema fields, reordered keys, added/removed and
duplicate tools, injection cues, extra arguments, invalid schemas and
reference-bearing schemas.

## Stretch challenge

Design a review workflow for approving a legitimate tool change. How would
you bind the stored pin to a particular authenticated server identity?

## Cleanup

No background server was started; the cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/08.1-pin-tool-definitions/cleanup.sh
```

## Tested

Documented commands, starter failure, setup/check preservation, and solution
checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
