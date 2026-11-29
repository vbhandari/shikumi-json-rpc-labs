# Shikumi Labs - JSON-RPC for Agentic Systems

*The protocol under MCP, A2A, LSP and agent tool calls: from one request typed by hand to a bridge between two agent protocols.*

This repository holds the lab files and step-by-step instructions for the Shikumi Labs JSON-RPC course: 11 modules and 20 hands-on labs. The videos teach the concepts; every lab here is something you run yourself on your own VM. It is written for backend engineers, SDEs and AI engineers who build or operate agentic systems.

## What you need (VM prerequisites)

- **One VM per learner:** Ubuntu 26.04 LTS (64-bit, amd64 or arm64). Fedora and Debian are covered by the same provisioning script but are untested, and Fedora is not expected to pass `bin/shikumi-check env` as written: its package map omits `python3-venv`, which the check requires.
- **Resources:** 2 vCPU, 4 GB RAM, 15 GB disk, outbound HTTPS (PyPI), SSH access from the host.
- **A host tool to make the VM:** [Multipass](https://canonical.com/multipass) or [Vagrant](https://developer.hashicorp.com/vagrant). Lab 0.1 walks through both.
- **Python 3.12 or newer** (Ubuntu 26.04 ships it). Modules 1 to 3 use only the standard library. From Module 4 on, the labs use two pinned virtual environments that `bin/shikumi-venv` builds (see [`requirements/`](requirements/)).
- **No API keys.** No lab calls a hosted model; the agent side is always a small deterministic program.

## Get the labs

```bash
git clone https://github.com/vbhandari/shikumi-json-rpc-labs.git
cd shikumi-json-rpc-labs
./vm/multipass.sh            # or: cd vm && vagrant up
```

cloud-init (Multipass) or `provision.sh` (Vagrant) installs the course packages, puts the repo at `~/shikumi-json-rpc-labs` inside the VM — cloud-init clones it, and `provision.sh --clone` updates that clone (or clones it if it is missing) — and builds both venvs. Then, inside the VM (`multipass shell shikumi-rpc` or `vagrant ssh`):

```bash
~/shikumi-json-rpc-labs/bin/shikumi-check env
```

To get updates later: `git -C ~/shikumi-json-rpc-labs pull`.

## How the labs work

- Each lab has its own folder under [`labs/`](labs/) with a `README.md` (goal, steps, checks, stretch challenge, cleanup) and three scripts:
  - `setup.sh` is step 0 in every lab. It copies the lab's starter files to `~/labs/<lab>` and checks prerequisites. Running it again never overwrites files you have changed.
  - `check.sh` verifies your result without changing anything, and exits 0 or 1. Run it as `bin/shikumi-check lab <lab>`, for example `bin/shikumi-check lab 4.1`.
  - `cleanup.sh` explains how to stop any server you started and keeps your work. It is safe to run twice.
- Starter files have `TODO` markers. Finished versions are in [`solutions/`](solutions/): try the lab first, then compare.
- `bin/shikumi-check all` runs every lab's `check.sh` in order and reports any missing lab from the 20-lab course index. It is for a completed course run: labs you have not started yet count as failures, so use `bin/shikumi-check lab <lab>` for one lab at a time while you are working through the course.
- Run the labs in order. Module 3 builds a JSON-RPC dispatcher and peer that illustrate patterns used later, and Module 10 builds on Modules 4 and 5.
- The default work and venv locations can be overridden: set `LAB_HOME` (default `~/labs`) and `VENV_HOME` (default `~/.venvs`) before running the lab scripts.
- `bin/wiretap` sits between a client and a stdio server and logs every line in both directions. Lab 2.1 introduces it; later labs use it whenever you need to see the wire.
- Every lab server listens on 127.0.0.1 only. Nothing in this repo is a real secret.
- After stopping your own servers, `bin/shikumi-reset` lists the course lab directories and asks before removing them. Other files in `~/labs` are kept; `--venvs` also selects the two course venvs.

## Lab index

| Lab | Module | Title | Time | Tested on Ubuntu 26.04 |
|---|---|---|---|---|
| [0.1](labs/00.1-provision-and-verify/README.md) | M00 | Provision and verify your lab VM | 30 min | Host checks passed; VM provisioning unverified |
| [1.1](labs/01.1-speak-json-rpc/README.md) | M01 | Speak JSON-RPC by hand | 20 min | Core workflow passed (26.04.1) |
| [1.2](labs/01.2-errors-and-batches/README.md) | M01 | Errors and batches: predict, then probe | 25 min | Core workflow passed (26.04.1) |
| [2.1](labs/02.1-stdio-framing/README.md) | M02 | NDJSON vs Content-Length, and the stray print() | 25 min | Core workflow passed (26.04.1) |
| [2.2](labs/02.2-http-and-sse/README.md) | M02 | 202 for notifications, a streamed reply, and Origin | 25 min | Core workflow passed (26.04.1) |
| [3.1](labs/03.1-build-a-dispatcher/README.md) | M03 | Build a dispatcher and pass the spec suite | 35 min | Core workflow passed (26.04.1) |
| [3.2](labs/03.2-build-a-peer/README.md) | M03 | Build a peer: pending calls, timeouts, cancellation, EOF | 35 min | Core workflow passed (26.04.1) |
| [4.1](labs/04.1-mcp-over-stdio/README.md) | M04 | An MCP server, driven raw over stdio | 30 min | Core workflow passed (26.04.1) |
| [4.2](labs/04.2-input-required/README.md) | M04 | Progress and the input_required round trip | 30 min | Core workflow passed (26.04.1) |
| [4.3](labs/04.3-mcp-over-http/README.md) | M04 | Streamable HTTP probes and a dual-era client | 35 min | Core workflow passed (26.04.1) |
| [5.1](labs/05.1-agent-card-and-send/README.md) | M05 | Agent Card and SendMessage by hand | 25 min | Core workflow passed (26.04.1) |
| [5.2](labs/05.2-a2a-streams-and-tasks/README.md) | M05 | Stream a task, pause on INPUT_REQUIRED, resume | 30 min | Core workflow passed (26.04.1) |
| [6.1](labs/06.1-tolerant-bridge-parser/README.md) | M06 | One parser for LSP, ACP and Codex transcripts | 30 min | Core workflow passed (26.04.1) |
| [7.1](labs/07.1-framework-integrations/README.md) | M07 | MCP tools in LangChain and PydanticAI | 30 min | Core workflow passed (26.04.1) |
| [8.1](labs/08.1-pin-tool-definitions/README.md) | M08 | Scan and pin tool definitions | 30 min | Core workflow passed (26.04.1) |
| [8.2](labs/08.2-seal-state-and-guard/README.md) | M08 | Seal requestState, and an Origin and Host guard | 30 min | Core workflow passed (26.04.1) |
| [9.1](labs/09.1-traceparent/README.md) | M09 | One trace across MCP and A2A | 30 min | Core workflow passed (26.04.1) |
| [9.2](labs/09.2-conformance-and-resilience/README.md) | M09 | Conformance probes, retries and a broken stream | 35 min | Core workflow passed (26.04.1) |
| [10.1](labs/10.1-mcp-to-a2a-bridge/README.md) | M10 | Capstone: build the MCP to A2A bridge | 60 min | Core workflow passed (26.04.1) |
| [10.2](labs/10.2-graded-extensions/README.md) | M10 | Capstone: graded extensions | 60 min | Core workflow passed (26.04.1) |

About 11 hours of lab time in total.

All 20 solution checks and the core learner workflows passed on an Ubuntu
26.04.1 host (x86-64, Python 3.14.4). Lab 0.1's machine report and environment
checks passed on that host; creating and provisioning a VM with Multipass or
Vagrant has not yet been verified.

## Modules

| Module | Title |
|---|---|
| M00 | Orientation and the lab VM |
| M01 | JSON-RPC 2.0: the message model |
| M02 | Transports: stdio framing, HTTP and SSE |
| M03 | Build it: a dispatcher and a peer |
| M04 | MCP: the modern wire, multi-round tool calls, Streamable HTTP |
| M05 | A2A: Agent Cards, messages, tasks and streams |
| M06 | Other JSON-RPC protocols: LSP, ACP, Codex app-server, MSP |
| M07 | Framework integrations |
| M08 | Security: tool poisoning, DNS rebinding, sealed state |
| M09 | Observability, testing and resilience |
| M10 | Capstone: a bridge between MCP and A2A |

## What is in this repository

| Path | Contents |
|---|---|
| [`labs/`](labs/) | One folder per lab |
| [`solutions/`](solutions/) | Finished files for every lab, by lab ID |
| [`app/`](app/) | The shared lab programs: the reference JSON-RPC core, the MCP weather server and the A2A trip agent |
| [`bin/`](bin/) | `shikumi-check`, `shikumi-reset`, `shikumi-venv`, `wiretap` and the shared `lib.sh` |
| [`requirements/`](requirements/) | Pinned packages for the two lab venvs |
| [`vm/`](vm/) | Multipass cloud-init, Vagrantfile, `provision.sh` and the package map |
| [`tests/`](tests/) | Unit tests that CI runs |

## Checks in CI

Every push runs shellcheck and `bash -n` on the scripts, yamllint, `py_compile` and the unit tests (Python 3.12 and 3.14), every lab's `check.sh` against `solutions/`, and a markdown link check, on GitHub's `ubuntu-26.04` runners. None of this replaces running the labs on a real VM.

## Copyright

© 2026 Vinay Bhandari and Shikumi Labs. All rights reserved.

This is not open-source software. See [LICENSE](https://github.com/vbhandari/shikumi-json-rpc-labs/blob/main/LICENSE). The repository is public; anyone may clone it and use the labs for learning, free of charge. No rights to reuse, redistribute, or use commercially are granted.
