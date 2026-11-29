#!/bin/bash
# shellcheck source=bin/lib.sh
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 2.2)"
say "Lab 2.2: HTTP and SSE"
if SHIKUMI_HTTP_SERVER="$W/http_rpc_server.py" \
  python3 "$SHIKUMI_REPO/tests/test_http_lab_server.py" -q; then
  ok "HTTP, notification, SSE and Origin behavior on an owned ephemeral port"
else
  bad "HTTP, notification, SSE and Origin behavior on an owned ephemeral port"
fi
finish
