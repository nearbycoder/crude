#!/usr/bin/env bash
# Build the standalone project driver from the same revision as the gallery.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $(uname -s) != Linux ]]; then
    echo "The Crude desktop starter needs Linux and X11. Try tools/build-daybook.sh for a browser app." >&2
    exit 1
fi
if [[ $# -lt 1 || $# -gt 2 || -z $1 || -e $1 || -L $1 ]]; then
    echo "Usage: tools/build-driver.sh NEW_OUTPUT [COMMIT]" >&2
    exit 2
fi
repo=${OIL_HOME:-../oil}
pin=${2:-$(<oil.lock)}
[[ $pin =~ ^[0-9a-f]{40}$ ]] || { echo "Invalid Oil lock" >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
# Export the compiler and its build inputs in one operation. A development
# checkout may have different templates, libraries or uncommitted edits.
source tools/driver-inputs.sh
git -C "$repo" archive "$pin" "${driver_inputs[@]}" | tar -xf - -C "$work"
(cd "$work/bootstrap" && sha256sum --check --quiet SHA256SUMS)
"$work/bootstrap/tools/odriver/build.sh" "$1"
