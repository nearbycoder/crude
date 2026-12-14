#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
if [[ -z ${CRUDE_OIL_SNAPSHOT:-} ]]; then
    tools/oil-snapshot.sh "$work/oil"
    export CRUDE_OIL_SNAPSHOT="$work/oil"
fi
seed="$CRUDE_OIL_SNAPSHOT/bootstrap/seeds/oil-$host"
sources=(src/{surface,semantics,flex}.oil examples/macos/model.oil tests/macos.oil)
"$seed" build --checked "${sources[@]}" -o "$work/model"
"$work/model" > "$work/model.json"
python3 - "$work/model.json" <<'PY'
import json, sys
children = json.load(open(sys.argv[1]))["children"]
assert [control["id"] for control in children] == list(range(1, 12))
assert len({control["key"] for control in children}) == 11
assert children[4]["role"] == "slider"
PY
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$seed" build --checked "${sources[@]}" -o "$work/model-arm64" --target linux-arm64
    "$QEMU_AARCH64" "$work/model-arm64" > "$work/arm64.json"
    cmp "$work/model.json" "$work/arm64.json"
    echo "Identical Cadence state on Linux x64 and ARM64"
fi
if [[ $host == macos-arm64 ]]; then
    tools/build-macos.sh "$work/Cadence.app"
    python3 tests/macos.py "$work/Cadence.app/Contents/MacOS/Cadence"
else
    tools/build-macos.sh --object "$work/Cadence.o"
    file "$work/Cadence.o" | grep 'Mach-O 64-bit arm64 object'
fi
