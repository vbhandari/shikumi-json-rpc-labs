#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 8.1)"
say "Lab 8.1: tool definition security"
if sdk_python "$SHIKUMI_REPO/tests/check_tool_security.py" \
  "$W/audit_tools.py" "$SHIKUMI_REPO/labs/08.1-pin-tool-definitions/files/tools.json"; then
  ok "description warnings, whole-definition pinning and argument validation"
else
  bad "description warnings, whole-definition pinning and argument validation"
fi
finish
