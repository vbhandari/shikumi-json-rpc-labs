#!/bin/bash
set -euo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
for f in bridge.py agent_client.py; do
  if [[ ! -f "$LAB_HOME/10.1/$f" ]]; then
    say "Complete Lab 10.1 first: $LAB_HOME/10.1/$f is missing."
    exit 1
  fi
done
lab_setup 10.2
cp -n "$LAB_HOME/10.1/bridge.py" "$LAB_HOME/10.2/bridge.py"
cp -n "$LAB_HOME/10.1/agent_client.py" "$LAB_HOME/10.2/agent_client.py"
