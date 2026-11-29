#!/bin/bash
# shellcheck source=bin/lib.sh
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 3.1)"
say "Lab 3.1: JSON-RPC dispatcher"
if python3 "$SHIKUMI_REPO/tests/check_dispatcher.py" "$W/jsonrpc_core.py"; then
  ok "dispatcher passes behavioral checks"
else
  bad "dispatcher passes behavioral checks"
fi
finish
