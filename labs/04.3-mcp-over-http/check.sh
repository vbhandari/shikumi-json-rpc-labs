#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 4.3)"
say "Lab 4.3: MCP HTTP and protocol eras"
if PYTHONPATH="$SHIKUMI_REPO/app${PYTHONPATH:+:$PYTHONPATH}" \
  sdk_python "$SHIKUMI_REPO/tests/check_mcp_http.py" \
  "$SHIKUMI_REPO/app/weather_server.py" "$W/probe.py"; then
  ok "HTTP probes and two fresh stdio connections"
else
  bad "HTTP probes and two fresh stdio connections"
fi
finish
