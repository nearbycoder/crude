#!/usr/bin/env bash
# Exercise the installed desktop protocol without a display server.
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
files=()
while IFS= read -r source; do files+=("$source"); done <examples/workspace/sources.txt
"$OIL" build --checked "${files[@]}" -o "$d/worker"
python3 tests/workspace.py "$d/worker"
"$OIL" build --checked src/surface.oil src/desktop/effects.oil tests/workspace.oil -o "$d/services"
"$d/services"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$OIL" build --checked "${files[@]}" -o "$d/arm" --target linux-arm64
    python3 -B - "$d/worker" "$QEMU_AARCH64" "$d/arm" <<'PY'
import sys
sys.path.insert(0,"tests")
from workspace import replay
assert replay(sys.argv[1])==replay(sys.argv[2:])
print("Compared Linux x64 and ARM64 desktop frames, tree and service trace")
PY
fi
