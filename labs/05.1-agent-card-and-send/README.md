# Lab 5.1: Agent Card and SendMessage by hand

**Module M05 · about 25 min · [Lab index](../../README.md#lab-index)**

**Goal:** Discover an A2A agent, build a JSON-RPC `SendMessage` request, and
retrieve the resulting task. Compare HTTP status with a JSON-RPC error.

## Before you start

Complete Lab 4.3. You need the pinned SDK environment. The supplied
[`trip_agent.py`](../../app/trip_agent.py) is a deterministic teaching agent:
it does not call an LLM or book travel. It listens only on loopback and keeps
tasks in memory, so restarting it discards them.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/05.1-agent-card-and-send/setup.sh
cd ~/labs/5.1
```

In another terminal, start the agent and leave it running for this lab:

```bash
~/.venvs/shikumi-sdk/bin/python \
  ~/shikumi-json-rpc-labs/app/trip_agent.py --port 8315
```

If the port is occupied, choose a free port, and use that port in every
command below. The checker starts its own server on a separate port.

## Step 1: Discover the agent

```bash
curl -sS http://127.0.0.1:8315/.well-known/agent-card.json | jq .
```

Find the agent's name, its `streaming` capability, the `plan_trip` skill and
the JSON-RPC interface's `protocolVersion`. An Agent Card describes an
endpoint and its capabilities; discovery alone does not authenticate that
endpoint. Do not follow untrusted card URLs in a real deployment.

## Step 2: Send and inspect a request by hand

```bash
curl -sS http://127.0.0.1:8315/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"SendMessage","params":{"message":{"role":"ROLE_USER","messageId":"manual-1","parts":[{"text":"Plan a trip to Kyoto"}]}}}' \
  | tee send.json | jq .
jq -e '.result.task.id' send.json >/dev/null || { echo "SendMessage failed; inspect send.json" >&2; exit 1; }
TASK_ID="$(jq -r '.result.task.id' send.json)"
curl -sS http://127.0.0.1:8315/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"GetTask\",\"params\":{\"id\":\"$TASK_ID\"}}" \
  | jq .
```

`SendMessage` returns a `result.task`; `GetTask` returns the task itself in
`result`. Find the task ID, context ID, state, and artifacts. They are
different from the JSON-RPC request ID, which correlates each response.
The pinned SDK requires `A2A-Version: 1.0`; its missing-header behavior is
specific to this version, not a rule for every JSON-RPC server.

## Step 3: Complete the client

Edit `agent_client.py`:

1. `fetch_card(client, base_url)` fetches the well-known path, raises for an
   unsuccessful HTTP status, and returns the decoded JSON object.
2. `message_params(text, *, task_id=None, context_id=None)` returns
   `{"message": ...}` with `role: "ROLE_USER"`, `parts: [{"text": text}]`,
   and a fresh `messageId` each time. Include `taskId` and `contextId` only
   when provided. These JSON keys use the protocol's camelCase spelling.
3. `call_rpc(client, base_url, method, params, request_id, *, version="1.0")`
   POSTs a JSON-RPC 2.0 envelope to `/`, raises for HTTP errors and returns
   the decoded envelope. Set `A2A-Version` unless `version` is `None`.
   Do not turn a JSON-RPC `error` into a success: return the envelope so the
   caller can inspect it.

The supplied main program uses a short timeout and disables environment proxy
discovery for the loopback connection. Run it:

```bash
~/.venvs/shikumi-sdk/bin/python agent_client.py | jq .
```

Why does a missing version header return `-32009`? What happens when the
client uses the older `message/send` method? Check both the HTTP status and
the JSON-RPC body instead of treating HTTP 200 as proof of RPC success.

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 5.1
```

The checker starts a real SDK agent on a free loopback port and verifies the
card, message IDs, request/response correlation, task lookup, errors and the
client command.

## Stretch challenge

Send a malformed JSON body and observe `-32700` with `id: null`. Contrast
this server's behavior with the MCP stdio observation in Lab 4.1.

## Cleanup

Stop the server you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/05.1-agent-card-and-send/cleanup.sh
```

## Tested

Core commands, starter failure, setup preservation, and solution checks passed
on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4, A2A SDK 1.3.1).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
