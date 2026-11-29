#!/bin/bash
# shellcheck source=bin/lib.sh
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 3.2)"
say "Lab 3.2: JSON-RPC peer"
if python3 "$SHIKUMI_REPO/tests/check_peer.py" "$W/jsonrpc_peer.py"; then
  ok "peer passes correlation, cancellation, remote-error, and EOF checks"
else
  bad "peer passes correlation, cancellation, remote-error, and EOF checks"
fi
finish
