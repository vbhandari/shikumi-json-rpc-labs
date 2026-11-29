#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 5.1)"
say "Lab 5.1: Agent Card and SendMessage"
if sdk_python "$SHIKUMI_REPO/tests/check_a2a_card.py" \
  "$SHIKUMI_REPO/app/trip_agent.py" "$W/agent_client.py"; then
  ok "discovery, messages, tasks and protocol errors"
else
  bad "discovery, messages, tasks and protocol errors"
fi
finish
