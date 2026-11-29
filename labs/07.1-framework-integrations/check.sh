#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
need_venv fw
export PYTHONDONTWRITEBYTECODE=1 PYDANTIC_AI_NO_BANNER=1
W="$(work_dir 7.1)"
say "Lab 7.1: LangChain and PydanticAI"
if fw_python "$SHIKUMI_REPO/tests/check_frameworks.py" \
  "$SHIKUMI_REPO/app/weather_server.py" "$W/frameworks.py" "$SDK_VENV/bin/python"; then
  ok "framework adapters, allowlists and actual MCP tool calls"
else
  bad "framework adapters, allowlists and actual MCP tool calls"
fi
finish
