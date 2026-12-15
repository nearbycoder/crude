#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
lib=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/list.oil src/slider.oil)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
oil=$OIL
tests/oil.sh
"$oil" build src/surface.oil src/png.oil tests/output.oil -o "$d/output" --target "$host"
python3 tests/output.py "$d/output"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$oil" build src/surface.oil src/png.oil tests/output.oil -o "$d/output-arm" --target linux-arm64
    python3 tests/output.py "$QEMU_AARCH64" "$d/output-arm"
fi

reject() {
    local status=0
    "$@" >"$d/partial" 2>"$d/error" || status=$?
    if [[ $status != 2 || -s $d/partial ]]; then
        echo "Expected rejection before output from $*" >&2
        exit 1
    fi
}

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
    reject "$d/crude" png "${args[@]}"
done
"$oil" build "${lib[@]}" examples/list.oil -o "$d/list" --target "$host"
"$d/list" tree down enter up | cmp - tests/list.json
"$d/list" tree end down up enter enter home up | cmp - tests/list.json
"$d/list" rgb down enter up >"$d/frame"
test "$(wc -c <"$d/frame")" = "$((480*384*3))"
"$d/list" rgb >"$d/default.rgb"
if cmp -s "$d/frame" "$d/default.rgb"; then exit 1; fi
reject "$d/list" rgb down bad

"$oil" build "${lib[@]}" tests/slider.oil -o "$d/slider-test" --target "$host"
"$d/slider-test"
for bad in zero gap grid duplicate; do reject "$d/slider-test" "$bad"; done
"$oil" build "${lib[@]}" src/script.oil examples/playback.oil examples/slider.oil -o "$d/slider" --target "$host"
keys=(right right right tab pageup tab right tab left)
taps=(tap 208 126 tap 348 210 tap 148 294 tap 348 294)
drag=(grab 155 126 move 185 600 release 215 600 tap 348 210 tap 148 294 tap 348 294)
for mode in tree a11y png rgb; do
    "$d/slider" "$mode" >"$d/before.$mode"
    "$d/slider" "$mode" grab 300 126 move 9999 0 escape | cmp - "$d/before.$mode"
    "$d/slider" "$mode" "${keys[@]}" >"$d/after.$mode"
    "$d/slider" "$mode" "${taps[@]}" | cmp - "$d/after.$mode"
    "$d/slider" "$mode" "${drag[@]}" | cmp - "$d/after.$mode"
    if cmp -s "$d/before.$mode" "$d/after.$mode"; then exit 1; fi
    reject "$d/slider" "$mode" right tap 30 150
done
cmp "$d/before.png" examples/slider.png
cmp "$d/after.tree" tests/slider-tree.json
cmp "$d/after.a11y" tests/slider-a11y.json
test "$(wc -c <"$d/after.rgb")" = "$((496*368*3))"
"$d/slider" --script examples/playback.json --tree - | cmp - "$d/after.tree"
"$d/slider" --a11y - --script - <examples/playback.json | cmp - "$d/after.a11y"
(umask 022; "$d/slider" --script examples/playback.json --snap "$d/shot.png")
test "$(stat -c %a "$d/shot.png")" = 644
(umask 077; "$d/slider" --script examples/playback.json --tree "$d/saved.json")
test "$(stat -c %a "$d/saved.json")" = 600
cmp "$d/saved.json" "$d/after.tree"
cmp "$d/shot.png" "$d/after.png"
reject "$d/slider" --snap "$d/shot.png"
cmp "$d/shot.png" "$d/after.png"
"$d/slider" rgb grab 148 126 move 178 126 >"$d/mid.rgb"
"$d/slider" --at 0.200 --script examples/playback.json --rgb - | cmp - "$d/mid.rgb"
printf '%s' '[{"x":208,"y":126,"type":"down"},{"type":"move","x":91,"y":401},{"type":"key","name":"Escape"}]' |
    "$d/slider" --script - --rgb - | cmp - "$d/before.rgb"
printf '%s' '[{"type":"drag","key":"volume","dx":-100}]' |
    "$d/slider" --script - --tree - | cmp - "$d/before.tree"
printf '%s' '[{"key":"position","hold":0}]' |
    "$d/slider" --script - --tree - | cmp - <("$d/slider" tree tap 248 198)
for invalid in '[] null' '{"events":[' '[{},]' '[{"type":"key","name":"typo"}]' \
    '[{"type":"tap","key":"missing"}]' '[{"key":"volume","key":"position"}]' \
    '[{"key":"volume","t":1.0001}]' '[{"key":"volume","t":01}]' '[{"key":"volume","t":86401}]' \
    '[{"t":2,"key":"volume"},{"t":1,"key":"position"}]' '[{"key":"volume","foo":0}]' \
    '[{"type":"key","name":"Tab"},{"x":2}]' '[{"type":"drag","dx":2,"x":2,"y":1}]'; do
    reject "$d/slider" --script - --snap "$d/partial.png" <<<"$invalid"
    test ! -e "$d/partial.png"
done
reject "$d/slider" --tree
reject "$d/slider" --snap - --tree -
reject "$d/slider" --at -1 --tree -
"$d/slider" --size 496x368 --snap - | cmp - examples/slider.png
"$d/slider" --size 384x368 --rgb - >"$d/small"
test "$(wc -c <"$d/small")" = "$((384*368*3))"
"$d/slider" --size 640x480 --script tests/resize.json --tree - >"$d/resized"
grep -Fq '"value":30,"bounds":[24,134,592,72]' "$d/resized"
grep -Fq '"value":25,"bounds":[24,302,592,72]' "$d/resized"
for bad in x480 640x 640x480x 640X480 383x368 384x367 2049x368 384x2017; do
    reject "$d/slider" --size "$bad" --tree -
done
for action in "tap 0 0" "tap 10" "tap x 90" "tap 12345 90" "move 1 2" "grab 35 90 tab" "release 3 4" "set" "set -1" "bad"; do
    read -r -a args <<<"$action"
    reject "$d/slider" png right "${args[@]}"
done
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$oil" build "${lib[@]}" tests/slider.oil -o "$d/slider-test-arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/slider-test-arm"
    "$oil" build "${lib[@]}" src/script.oil examples/playback.oil examples/slider.oil -o "$d/slider-arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/slider-arm" --script examples/playback.json --at 0.2 --rgb - | cmp - "$d/mid.rgb"
    "$QEMU_AARCH64" "$d/slider-arm" --script examples/playback.json --tree - | cmp - "$d/after.tree"
    "$QEMU_AARCH64" "$d/slider-arm" --script examples/playback.json --snap - | cmp - "$d/after.png"
    (umask 022; "$QEMU_AARCH64" "$d/slider-arm" --script examples/playback.json --snap "$d/shot-arm.png")
    test "$(stat -c %a "$d/shot-arm.png")" = 644
    cmp "$d/shot-arm.png" "$d/after.png"
    "$QEMU_AARCH64" "$d/slider-arm" --size 640x480 --script tests/resize.json --tree - | cmp - "$d/resized"
    for mode in tree a11y png rgb; do
        "$QEMU_AARCH64" "$d/slider-arm" "$mode" | cmp - "$d/before.$mode"
        "$QEMU_AARCH64" "$d/slider-arm" "$mode" "${drag[@]}" | cmp - "$d/after.$mode"
    done
    echo "Identical x64 and ARM64 slider trees, accessibility ranges, RGB and PNG"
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
tests/registry.sh
tests/gallery.sh
tests/semantics.sh
tests/tui.sh
tests/workspace.sh
tests/grapheme.sh
tests/forms.sh
tests/daybook.sh
python3 tests/transition.py --pointer
python3 tests/adaptive.py
tests/virtuallist.sh
python3 tests/image.py
python3 tests/pixeldiff.py
if [[ -n ${XVFB:-} ]]; then
    tests/window.sh
    tests/x11-desktop.sh
    tests/x11-reader.sh
fi
