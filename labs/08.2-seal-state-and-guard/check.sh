#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 8.2)"
say "Lab 8.2: sealed state and loopback guards"
if sdk_python "$SHIKUMI_REPO/tests/check_state_security.py" \
  "$W/secure_state.py" "$SHIKUMI_REPO/app/weather_server.py"; then
  ok "tampering, expiry, exact Host/Origin checks and live SDK guards"
else
  bad "tampering, expiry, exact Host/Origin checks and live SDK guards"
fi
finish
