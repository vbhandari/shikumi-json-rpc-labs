#!/bin/bash
set -uo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 6.1)"
say "Lab 6.1: protocol transcript parser"
if python3 "$SHIKUMI_REPO/tests/check_bridge_parser.py" \
  "$W/bridge_parser.py" "$SHIKUMI_REPO/labs/06.1-tolerant-bridge-parser/files/transcripts.json"; then
  ok "framing, normalization and malformed-input handling"
else
  bad "framing, normalization and malformed-input handling"
fi
finish
