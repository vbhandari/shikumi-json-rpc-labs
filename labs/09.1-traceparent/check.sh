#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 9.1)"
if [[ "${SHIKUMI_SOLUTIONS:-0}" == 1 ]]; then
  EXTRA_PATH="$SHIKUMI_REPO/solutions/5.1:$SHIKUMI_REPO/app"
else
  EXTRA_PATH="$W"
fi
say "Lab 9.1: traceparent propagation"
if PYTHONPATH="$EXTRA_PATH${PYTHONPATH:+:$PYTHONPATH}" \
  sdk_python "$SHIKUMI_REPO/tests/check_traceparent.py" \
  "$W/trace_calls.py" "$SHIKUMI_REPO/app/weather_server.py" "$SHIKUMI_REPO/app/trip_agent.py"; then
  ok "header validation and actual MCP/A2A HTTP propagation"
else
  bad "header validation and actual MCP/A2A HTTP propagation"
fi
finish
