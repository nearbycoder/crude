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
# Linux and macOS describe the same Mach-O object in different word orders.
check_arm64_object() {
    python3 -IB - "$1" <<'PY'
import struct, sys
with open(sys.argv[1], "rb") as image:
    magic, cpu, _, kind = struct.unpack("<4I", image.read(16))
if (magic, cpu, kind) != (0xfeedfacf, 0x0100000c, 1):
    sys.exit("Expected a 64-bit ARM64 Mach-O relocatable object in " + sys.argv[1])
PY
}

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
    check_arm64_object "$work/Cadence.o"
fi

# Exercise the official Oil starter alongside Cadence's custom AppKit bridge.
# Older comparison snapshots only have the compiler.
omac=$CRUDE_OIL_SNAPSHOT/bootstrap/tools/omac
if [[ -f $omac/mac-app/App.pack ]]; then
    driver=$work/omac
    app=$work/Focus
    if [[ $host == macos-arm64 ]]; then
        "$omac/build.sh" "$driver"
    else
        "$omac/build.sh" --cross "$driver"
    fi
    "$driver" new "$app" --template mac-app --menu-bar --crude
    cmp LICENSE "$app/vendor/crude/LICENSE.txt"
    "$driver" lock "$app" | cmp - "$app/Oil.lock"
    "$driver" lock "$app" --appkit | cmp - "$app/App.lock"
    "$driver" check "$app" --checked
    "$driver" check "$app" --appkit --checked
    "$driver" object "$app" --appkit --checked -o "$work/Focus.o"
    check_arm64_object "$work/Focus.o"
    "$seed" build --checked "$app"/src/{timer,main}.oil -o "$work/countdown"
    test "$("$work/countdown")" = 1498

    # Also check this checkout's surface when it differs from the vendored one.
    if ! cmp -s src/surface.oil "$app/vendor/crude/surface.oil"; then
        cp src/surface.oil "$app/vendor/crude/surface.oil"
        "$driver" lock "$app" --appkit > "$work/App.lock"
        mv "$work/App.lock" "$app/App.lock"
        "$driver" check "$app" --appkit --checked
    fi
    if [[ $host == macos-arm64 ]]; then
        export OMAC_CACHE_DIR="$work/cache"
        "$driver" test "$app" --checked
        "$driver" bundle "$app" --release -o "$work/Focus.app"
        codesign --verify --deep --strict "$work/Focus.app"
        cmp LICENSE "$work/Focus.app/Contents/Resources/Crude-LICENSE.txt"
    fi
    echo "Verified the checked omac window, menu bar and Crude canvas on $host"
fi
