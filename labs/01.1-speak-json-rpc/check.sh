#!/bin/bash
# shellcheck source=bin/lib.sh
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
W="$(work_dir 1.1)"
say "Lab 1.1: Speak JSON-RPC by hand"
if python3 - "$W/answers.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    got = json.load(f)
expected = [
    {"kind": "request", "respond": True, "response_id": 0},
    {"kind": "notification", "respond": False, "response_id": None},
    {"kind": "success", "respond": False, "response_id": None},
    {"kind": "error", "respond": False, "response_id": None},
]
if got != expected:
    print("  FAIL  answers.json does not match the JSON-RPC message semantics")
    print("        expected:", expected)
    raise SystemExit(1)
print("  PASS  request, notification, success and error are classified")
print("  PASS  IDs are distinguished from absent IDs")
PY
then
  :
else
  bad "message classifications and response IDs"
fi
finish
