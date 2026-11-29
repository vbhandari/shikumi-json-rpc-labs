#!/bin/bash
# shellcheck source=bin/lib.sh
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
W="$(work_dir 1.2)"
say "Lab 1.2: Errors and batches"
if python3 - "$W/answers.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    got = json.load(f)
expected = {
    "parse": {"code": -32700, "id": None},
    "invalid_request": {"code": -32600, "id": None},
    "method_not_found": {"code": -32601, "id": 2},
    "invalid_params": {"code": -32602, "id": 3},
    "application_error": {"code": -32001, "id": "job-4"},
    "batch_response_count": 2,
}
if got != expected:
    print("  FAIL  expected:", expected)
    print("        received:", got)
    raise SystemExit(1)
print("  PASS  standard and application error codes")
print("  PASS  batch omits the notification response")
PY
then
  :
else
  bad "error and batch answers"
fi
finish
