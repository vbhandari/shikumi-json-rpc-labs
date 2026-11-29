#!/bin/bash
# shellcheck source=bin/lib.sh
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/../../bin/lib.sh"
lab_setup 2.1
