#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 4.2)"
say "Lab 4.2: MCP input_required round trip"
if sdk_python "$SHIKUMI_REPO/tests/check_mcp_mrtr.py" \
  "$SHIKUMI_REPO/app/weather_server.py" "$W/book_table.py"; then
  ok "elicitation round trip and requestState validation"
else
  bad "elicitation round trip and requestState validation"
fi
finish
