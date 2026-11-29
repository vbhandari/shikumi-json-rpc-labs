#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 9.2)"
if [[ "${SHIKUMI_SOLUTIONS:-0}" == 1 ]]; then
  EXTRA_PATH="$SHIKUMI_REPO/solutions/5.1:$SHIKUMI_REPO/solutions/5.2"
else
  EXTRA_PATH="$W"
fi
say "Lab 9.2: conformance and recovery"
if PYTHONPATH="$EXTRA_PATH${PYTHONPATH:+:$PYTHONPATH}" \
  sdk_python "$SHIKUMI_REPO/tests/check_resilience.py" \
  "$W/resilience.py" "$SHIKUMI_REPO/app/trip_agent.py"; then
  ok "conformance, retry policy and interrupted-stream recovery"
else
  bad "conformance, retry policy and interrupted-stream recovery"
fi
finish
