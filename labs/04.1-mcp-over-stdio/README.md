# Lab 4.1: An MCP server, driven raw over stdio

**Module M04 · about 30 min · [Lab index](../../README.md#lab-index)**

**Goal:** Publish two Python functions as MCP tools, then inspect discovery,
schemas, structured output, and errors without an MCP client library.

## Before you start

- Complete Labs 2.1 and 3.1.
- Create the pinned SDK environment once:

  ```bash
  ~/shikumi-json-rpc-labs/bin/shikumi-venv sdk
  ```

- These instructions use MCP SDK **2.3.0** and the **2026-07-28** wire era.
  MCP builds on JSON-RPC but adds its own methods, metadata and transport rules.

## Step 0: Copy the starter

```bash
~/shikumi-json-rpc-labs/labs/04.1-mcp-over-stdio/setup.sh
cd ~/labs/4.1
```

Re-running setup preserves your edits. Open `weather_server.py` and implement
the TODOs:

1. Define `Forecast` with `city: str` and `temp_c: float`.
2. Register `add(a: int, b: int) -> int` and
   `get_weather(city: str) -> Forecast` as MCP tools using `@server.tool()`.
3. Return `a + b` and a forecast for the supplied city with `temp_c=21.5`.
   The weather is deliberately deterministic; no external API is called.
4. Do not write diagnostic text to stdout: it carries protocol messages.

## Step 1: Discover the server

Start the server under the wire tap. It stays open until stdin reaches EOF.

```bash
~/shikumi-json-rpc-labs/bin/wiretap --log wire.log -- \
  ~/.venvs/shikumi-sdk/bin/python weather_server.py
```

Paste this single line into the running server:

```json
{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
```

Find `supportedVersions` and `resultType` in the reply. A modern call carries
the version and capabilities in `params._meta`; this is not the legacy
`initialize` handshake. Note that `server/discover` is the pinned MCP SDK
2.3.0's 2026-era discovery method, not the public MCP specification's
`initialize` — do not carry it into real MCP work.

## Step 2: List and call tools

In the same terminal, paste each line separately:

```json
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"add","arguments":{"a":20,"b":22},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"get_weather","arguments":{"city":"Austin"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
```

Compare each input/output schema with the function annotations. The `add`
result has `structuredContent.result = 42`; the forecast has separate `city`
and `temp_c` fields. Close stdin with **Ctrl-D** and inspect `wire.log`. The
log contains request data: never use real secrets in this lab.

## Step 3: Test errors

The checker launches your server on a fresh stdio connection. It checks valid
calls with several inputs, an invalid argument, an unknown method, and an
unknown tool:

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check lab 4.1
```

For the pinned SDK, an unknown tool is returned as `result.isError: true`;
the protocol specifies an invalid-params JSON-RPC error for an unknown tool.
Treat this as a **version-specific SDK divergence**, not a rule of JSON-RPC.

## Stretch challenge

Use the [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector)
with this server if you already have Node installed. Compare what it displays
with `wire.log`; the Inspector is optional and is not required by the check.

## Cleanup

Exit the server with Ctrl-D. The cleanup script leaves your work and wire log
in place:

```bash
~/shikumi-json-rpc-labs/labs/04.1-mcp-over-stdio/cleanup.sh
```

## Tested

Core commands, starter failure, setup preservation, and solution checks passed
on an Ubuntu 26.04.1 host (x86-64, Python 3.14.4, MCP SDK 2.3.0).

---

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.
