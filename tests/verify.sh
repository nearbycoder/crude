#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
oil=${OIL:-../oil/bootstrap/seeds/oil-$host}
lib=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/list.oil)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
"$oil" build "${lib[@]}" tests/logic.oil -o "$d/test" --target "$host"
"$d/test"
"$oil" build "${lib[@]}" examples/console.oil -o "$d/crude" --target "$host"
"$d/crude" png | cmp - examples/console.png
"$d/crude" tree | cmp - tests/default.json
"$d/crude" tree tab press >"$d/toggled"
"$d/crude" tree tap 350 240 | cmp - "$d/toggled"
if cmp -s "$d/toggled" tests/default.json; then exit 1; fi
"$d/crude" png tab press >"$d/toggled.png"
"$d/crude" png tap 350 240 | cmp - "$d/toggled.png"
if cmp -s "$d/toggled.png" examples/console.png; then exit 1; fi
for action in "tap 0 0" "tap x y" "tap 5" "unknown"; do
    read -r -a args <<<"$action"
    rc=0
    "$d/crude" png "${args[@]}" >"$d/partial" 2>"$d/error" || rc=$?
    test "$rc" = 2 && test ! -s "$d/partial" || exit 1
done
"$oil" build "${lib[@]}" examples/list.oil -o "$d/list" --target "$host"
"$d/list" tree down enter up | cmp - tests/list.json
"$d/list" tree end down up enter enter home up | cmp - tests/list.json
"$d/list" rgb down enter up >"$d/frame"
test "$(wc -c <"$d/frame")" = "$((480*384*3))"
"$d/list" rgb >"$d/default.rgb"
if cmp -s "$d/frame" "$d/default.rgb"; then exit 1; fi
rc=0
"$d/list" rgb down bad >"$d/partial" 2>"$d/error" || rc=$?
test "$rc" = 2 && test ! -s "$d/partial" || exit 1
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$oil" build "${lib[@]}" examples/list.oil -o "$d/list-arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/list-arm" tree down enter up | cmp - tests/list.json
    "$QEMU_AARCH64" "$d/list-arm" rgb | cmp - "$d/default.rgb"
    "$QEMU_AARCH64" "$d/list-arm" rgb down enter up | cmp - "$d/frame"
    echo "Identical x64 and ARM64 RGB pixels before and after selection"
    "$oil" build "${lib[@]}" examples/console.oil -o "$d/arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/arm" tree | cmp - tests/default.json
    "$QEMU_AARCH64" "$d/arm" png | cmp - examples/console.png
    "$QEMU_AARCH64" "$d/arm" png tab press | cmp - "$d/toggled.png"
fi
echo "Verified Crude actions, layout, tree and PNG output"
