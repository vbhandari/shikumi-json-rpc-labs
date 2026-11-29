#!/bin/bash
set -euo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
if [[ ! -f "$LAB_HOME/5.1/agent_client.py" ]]; then
  say "Complete Lab 5.1 first: $LAB_HOME/5.1/agent_client.py is missing."
  exit 1
fi
lab_setup 9.1
cp -n "$LAB_HOME/5.1/agent_client.py" "$LAB_HOME/9.1/agent_client.py"
cp -n "$SHIKUMI_REPO/app/mcp_stdio.py" "$LAB_HOME/9.1/mcp_stdio.py"
