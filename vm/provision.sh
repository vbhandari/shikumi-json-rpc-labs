#!/bin/bash
# Prepare a lab VM. Ubuntu first; Fedora and Debian are alternates (untested).
# Usage: sudo bash provision.sh [--clone USER]
# With --clone, it also clones (or updates) the repo for USER and builds both lab venvs.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_URL="https://github.com/vbhandari/shikumi-json-rpc-labs.git"
REPO_NAME="shikumi-json-rpc-labs"
CLONE_USER=""
[[ "${1:-}" == "--clone" ]] && CLONE_USER="${2:?--clone needs a user name}"

[[ $EUID -eq 0 ]] || { echo "run as root (sudo)"; exit 1; }

# shellcheck source=/dev/null
. /etc/os-release
case "${ID}:${ID_LIKE:-}" in
  ubuntu:*) FAMILY=ubuntu; COL=2 ;;
  debian:*) FAMILY=debian; COL=4 ;;
  fedora:*|*:*fedora*|*:*rhel*) FAMILY=fedora; COL=3 ;;
  *) echo "unsupported distro: $PRETTY_NAME"; exit 1 ;;
esac
echo "Provisioning $PRETTY_NAME as $FAMILY"

mapfile -t PKGS < <(awk -v c="$COL" '!/^#/ && NF { if ($c != "-") print $c }' "$HERE/packages.map")

if [[ $FAMILY == fedora ]]; then
  dnf -y install "${PKGS[@]}"
else
  # Never wait for input: no debconf or needrestart prompts, keep existing config files.
  export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a NEEDRESTART_SUSPEND=1
  APT=(-y -o Dpkg::Use-Pty=0
    -o Dpkg::Options::=--force-confdef
    -o Dpkg::Options::=--force-confold)
  apt-get update </dev/null
  apt-get install "${APT[@]}" "${PKGS[@]}" </dev/null
fi

if [[ -n $CLONE_USER ]]; then
  home="$(getent passwd "$CLONE_USER" | cut -d: -f6)"
  if [[ -d "$home/$REPO_NAME/.git" ]]; then
    runuser -u "$CLONE_USER" -- git -C "$home/$REPO_NAME" pull --ff-only
  else
    runuser -u "$CLONE_USER" -- git clone "$REPO_URL" "$home/$REPO_NAME"
  fi
  runuser -u "$CLONE_USER" -- mkdir -p "$home/labs"
  # The venvs need the network (PyPI); a failure here is not fatal, but Lab 0.1
  # does not retry it — run bin/shikumi-venv sdk|fw yourself later.
  for v in sdk fw; do
    runuser -u "$CLONE_USER" -- env HOME="$home" "$home/$REPO_NAME/bin/shikumi-venv" "$v" ||
      echo "note: venv $v not built; run ~/$REPO_NAME/bin/shikumi-venv $v later"
  done
fi

echo "Done. Next: ~/$REPO_NAME/bin/shikumi-check env"
