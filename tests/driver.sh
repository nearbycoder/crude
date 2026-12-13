#!/usr/bin/env bash
# Exercise the shipped Crude starter and compare its output to this tree.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
pin=${1:-$(<oil.lock)}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
tools/build-driver.sh "$work/odriver" "$pin"
if tools/build-driver.sh "$work/odriver" "$pin" 2>/dev/null; then
    echo 'Existing driver was overwritten' >&2
    exit 1
fi
tools/oil-snapshot.sh "$work/compiler" "$pin"
oil="$work/compiler/bootstrap/seeds/oil-$host"
driver="$work/odriver"
app="$work/counter"
"$driver" new "$app" --template desktop
cmp LICENSE "$app/vendor/LICENSE"
"$driver" lock "$app" | cmp - "$app/Oil.lock"
"$driver" check "$app" --checked
"$driver" test "$app" --checked
"$driver" build "$app" --checked -o "$work/installed"
"$work/installed" --preview > "$work/installed.ppm"
"$driver" run "$app" --checked -- --preview | cmp - "$work/installed.ppm"
src=(src/surface.oil src/text.oil src/x11.oil "$app/src/main.oil")
"$oil" build --checked "${src[@]}" -o "$work/current"
"$work/current" --preview | cmp - "$work/installed.ppm"
echo "Verified the locked Crude starter against $host source rendering"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$oil" build --checked "${src[@]}" -o "$work/arm" --target linux-arm64
    "$QEMU_AARCH64" "$work/arm" --preview | cmp - "$work/installed.ppm"
    echo "Verified the same frame on Linux ARM64 under QEMU"
fi
python3 -IB tests/driver.py "$work" "$oil"
"$driver" check "$app" --checked >/dev/null
