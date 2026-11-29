#!/bin/bash
# Shared helpers for lab scripts. Source it; do not run it.
# shellcheck disable=SC2034  # variables are used by the scripts that source this file

SHIKUMI_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAB_HOME="${LAB_HOME:-$HOME/labs}"
VENV_HOME="${VENV_HOME:-$HOME/.venvs}"
SDK_VENV="$VENV_HOME/shikumi-sdk"
FW_VENV="$VENV_HOME/shikumi-fw"
CHECK_FAILS=0

say()  { printf '%s\n' "$*"; }
ok()   { printf '  PASS  %s\n' "$*"; }
bad()  { printf '  FAIL  %s\n' "$*"; CHECK_FAILS=$((CHECK_FAILS + 1)); }
note() { printf '  NOTE  %s\n' "$*"; }

# check "description" command [args...]: run quietly, report PASS or FAIL.
check() {
  local desc="$1"; shift
  if "$@" >/dev/null 2>&1; then ok "$desc"; else bad "$desc"; fi
}

need_cmd() {
  local c
  for c in "$@"; do
    check "command available: $c" command -v "$c"
  done
}

# Fail the calling script if any check failed.
finish() {
  if [[ $CHECK_FAILS -eq 0 ]]; then
    say "All checks passed."
  else
    say "$CHECK_FAILS check(s) failed."
    exit 1
  fi
}

# lab_dir 4.1 -> .../labs/04.1-slug
lab_dir() {
  local d padded
  printf -v padded '%02d.%s' "${1%%.*}" "${1#*.}"
  for d in "$SHIKUMI_REPO"/labs/"$padded"-*; do
    [[ -d "$d" ]] && { echo "$d"; return 0; }
  done
  return 1
}

# lab_setup ID: copy the lab's files/ into ~/labs/ID (step 0 of every lab).
# Existing files are kept, so rerunning setup never overwrites your work.
lab_setup() {
  local id="$1" src
  src="$(lab_dir "$id")/files"
  mkdir -p "$LAB_HOME/$id"
  if [[ -d "$src" ]]; then
    cp -R -n "$src/." "$LAB_HOME/$id/"
  fi
  say "Lab $id files are in $LAB_HOME/$id"
}

# work_dir ID: where check.sh looks for the learner's files.
# SHIKUMI_SOLUTIONS=1 points it at solutions/ID instead (used by CI).
work_dir() {
  if [[ "${SHIKUMI_SOLUTIONS:-0}" == 1 ]]; then
    echo "$SHIKUMI_REPO/solutions/$1"
  else
    echo "$LAB_HOME/$1"
  fi
}

# need_venv sdk|fw: stop the lab early with a clear message if the venv is missing.
need_venv() {
  local v
  case "$1" in
    sdk) v="$SDK_VENV" ;;
    fw)  v="$FW_VENV" ;;
    *)   say "need_venv: unknown venv $1"; return 2 ;;
  esac
  if [[ ! -x "$v/bin/python" ]]; then
    say "The $1 venv is missing. Run: $SHIKUMI_REPO/bin/shikumi-venv $1"
    exit 1
  fi
}

sdk_python() { "$SDK_VENV/bin/python" "$@"; }
fw_python()  { "$FW_VENV/bin/python" "$@"; }

# wait_port PORT [SECONDS]: wait until something listens on 127.0.0.1:PORT.
wait_port() {
  local port="$1" secs="${2:-10}" i
  for ((i = 0; i < secs * 10; i++)); do
    if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then return 0; fi
    sleep 0.1
  done
  return 1
}

port_free() {
  ! (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null
}

http_status() {
  curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$@"
}
