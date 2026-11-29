#!/bin/bash
set -euo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
lab_setup 4.3
cp -n "$SHIKUMI_REPO/app/mcp_stdio.py" "$LAB_HOME/4.3/mcp_stdio.py"
