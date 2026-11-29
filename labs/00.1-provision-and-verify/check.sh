#!/bin/bash
# shellcheck source=bin/lib.sh
set -uo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
W="$(work_dir 0.1)"
say "Lab 0.1: Provision and verify your lab VM"
check "vm-report.json exists" test -f "$W/vm-report.json"
if [[ -f "$W/vm-report.json" ]]; then
  if python3 - "$W/vm-report.json" <<'PY'
import json, os, platform, sys
with open(sys.argv[1], encoding="utf-8") as f:
    report = json.load(f)
assert report["distro"] == "Ubuntu 26.04"
version = report["python"]
assert isinstance(version, list) and len(version) == 2
assert all(isinstance(part, int) and not isinstance(part, bool) for part in version)
assert tuple(version) >= (3, 12)
assert report["architecture"] in ("x86_64", "aarch64")
if os.environ.get("SHIKUMI_SOLUTIONS") != "1":
    release = platform.freedesktop_os_release()
    assert release.get("ID") == "ubuntu" and release.get("VERSION_ID") == "26.04"
    assert version == list(sys.version_info[:2])
    assert report["architecture"] == platform.machine()
PY
  then
    ok "VM report has the required values"
  else
    bad "VM report has the required values"
  fi
fi
finish
