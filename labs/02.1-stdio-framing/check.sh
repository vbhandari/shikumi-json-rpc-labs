#!/bin/bash
# shellcheck source=bin/lib.sh
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
export PYTHONDONTWRITEBYTECODE=1
W="$(work_dir 2.1)"
say "Lab 2.1: stdio framing"
if python3 "$SHIKUMI_REPO/tests/check_stdio_framing.py" "$W/stdio_server.py"; then
  ok "external client verifies both framings and clean stdout"
else
  bad "external client verifies both framings and clean stdout"
fi
finish
