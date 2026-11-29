# Lab 7.1: MCP tools in LangChain and PydanticAI

**Module M07 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Adapt real MCP tools into two frameworks, expose only an allowlist,
and execute deterministic tool calls without an API key.

## Before you start

Complete Lab 4.3. You need both pinned environments:

```bash
~/shikumi-json-rpc-labs/bin/shikumi-venv sdk
~/shikumi-json-rpc-labs/bin/shikumi-venv fw
```

They are separate because the LangChain adapter uses MCP 1.x while the shared
server uses MCP 2.x. This exercise tests the pinned versions' legacy client
against the dual-era server; do not assume arbitrary versions interoperate.
No hosted model is used. PydanticAI's `TestModel` generates deterministic
calls locally.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/07.1-framework-integrations/setup.sh
cd ~/labs/7.1
```

In another terminal start the shared server, or use one already running:

```bash
~/.venvs/shikumi-sdk/bin/python \
  ~/shikumi-json-rpc-labs/app/weather_server.py --http --port 8314
```

## Step 1: LangChain adapter

Implement `langchain_demo(url, allowed_names, a, b)` in `frameworks.py`:

1. Construct `MultiServerMCPClient` with a `weather` connection using
   `transport: "streamable_http"`, the given URL, a short timeout and the
   supplied `direct_http_client` factory. Discover with
   `await client.get_tools(server_name="weather")`.
2. Select tools by exact name from `allowed_names`. If `add` is not allowed
   or advertised, raise `ValueError` rather than calling it.
3. Call the allowed `add` using `await tool.ainvoke({"a": a, "b": b})`.
   The pinned adapter returns text content blocks; read the numeric text.
4. Return `{"discovered": sorted_names, "exposed": sorted_allowed_names,
   "sum": integer_result}`. Never expose a discovered tool merely because
   a server offered it.

## Step 2: PydanticAI toolset

Implement `pydantic_demo(url, allowed_names)`. Reject an empty allowlist.
Create `MCPToolset(url, http_client=...)` with a scoped `httpx.AsyncClient`
that has a timeout and `trust_env=False`. Wrap it in `FilteredToolset`;
the filter receives a context and a tool definition and should admit only
exact names in `allowed_names`.

Run `Agent(TestModel(call_tools="all"), toolsets=[filtered])` with a short
prompt. Inspect `result.all_messages()`: extract `ToolCallPart` names and
`args_as_dict()`, and `ToolReturnPart` names and contents. Return
`{"calls": [{"name": ..., "args": ...}], "returns": [{"name": ...,
"value": ...}], "output": result.output}`.

Because `TestModel` requests *all exposed tools*, seeing only `add` is
evidence that filtering occurs before the model gets its tool definitions.
An allowlist does not verify a tool's description or code; that is the next
module's security problem.

## Step 3: Run and inspect

```bash
~/.venvs/shikumi-fw/bin/python frameworks.py | jq .
```

Compare the discovered and exposed names. Which values did the test model
choose, and what did the real MCP server return?

## Checks

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 7.1
```

The checker starts its own MCP 2.x server using the SDK environment and runs
both actual framework clients from the separate 1.x environment. It checks
different inputs, one- and two-tool allowlists, and that disallowed `add`
cannot be invoked through the learner function.

## Stretch challenge

Allow only `get_weather` in the PydanticAI run and inspect the call and
structured return. Why is exposing all of a server's tools risky?

## Cleanup

Stop the server you started with Ctrl-C. The cleanup script keeps your work.

```bash
~/shikumi-json-rpc-labs/labs/07.1-framework-integrations/cleanup.sh
```

## Tested

Documented commands, starter failure, setup/check preservation, and live
cross-era checks passed on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
