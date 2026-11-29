#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 4.1)"
say "Lab 4.1: MCP over stdio"
if sdk_python "$SHIKUMI_REPO/tests/check_mcp_stdio.py" "$W/weather_server.py"; then
  ok "discovery, schemas, tool calls and errors"
else
  bad "discovery, schemas, tool calls and errors"
fi
finish
