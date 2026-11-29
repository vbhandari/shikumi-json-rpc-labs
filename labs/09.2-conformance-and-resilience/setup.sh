#!/bin/bash
set -euo pipefail
# shellcheck source=bin/lib.sh
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
need_venv sdk
for f in agent_client.py task_client.py; do
  if [[ ! -f "$LAB_HOME/5.2/$f" ]]; then
    say "Complete Lab 5.2 first: $LAB_HOME/5.2/$f is missing."
    exit 1
  fi
done
lab_setup 9.2
cp -n "$LAB_HOME/5.2/agent_client.py" "$LAB_HOME/9.2/agent_client.py"
cp -n "$LAB_HOME/5.2/task_client.py" "$LAB_HOME/9.2/task_client.py"
