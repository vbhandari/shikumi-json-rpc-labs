#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 10.1)"
if [[ "${SHIKUMI_SOLUTIONS:-0}" == 1 ]]; then
  EXTRA_PATH="$SHIKUMI_REPO/solutions/5.1:$SHIKUMI_REPO/app"
else
  EXTRA_PATH="$W:$SHIKUMI_REPO/app"
fi
say "Lab 10.1: MCP-to-A2A bridge"
if PYTHONPATH="$EXTRA_PATH${PYTHONPATH:+:$PYTHONPATH}" \
  sdk_python "$SHIKUMI_REPO/tests/check_capstone.py" \
  "$W/bridge.py" "$SHIKUMI_REPO/app/trip_agent.py"; then
  ok "discovery, live delegation, input checks and downstream failures"
else
  bad "discovery, live delegation, input checks and downstream failures"
fi
finish
