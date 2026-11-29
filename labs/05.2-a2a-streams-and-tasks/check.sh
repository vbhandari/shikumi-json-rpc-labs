#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 5.2)"
if [[ "${SHIKUMI_SOLUTIONS:-0}" == 1 ]]; then
  CLIENT_DIR="$SHIKUMI_REPO/solutions/5.1"
else
  CLIENT_DIR="$W"
fi
say "Lab 5.2: A2A streams and task lifecycle"
if PYTHONPATH="$CLIENT_DIR${PYTHONPATH:+:$PYTHONPATH}" \
  sdk_python "$SHIKUMI_REPO/tests/check_a2a_tasks.py" \
  "$SHIKUMI_REPO/app/trip_agent.py" "$W/task_client.py"; then
  ok "SSE, pause/resume and task errors"
else
  bad "SSE, pause/resume and task errors"
fi
finish
