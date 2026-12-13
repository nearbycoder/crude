#!/usr/bin/env bash
# Run against an isolated, authenticated X server. Never use the desktop display.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
server=${XVFB:-Xvfb}
d=$(mktemp -d)
pid=
cleanup() {
    if [[ -n $pid ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" || true; fi
    rm -rf "$d"
}
trap cleanup EXIT
source tools/oil-env.sh "$d" "$host"
oil=$OIL
lib=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/slider.oil examples/playback.oil)
window=("${lib[@]}" src/x11.oil src/x11_controls.oil examples/window_loop.oil)
"$oil" build "${lib[@]}" src/script.oil examples/slider.oil -o "$d/headless" --target "$host"
"$d/headless" rgb >"$d/before"
"$d/headless" --size 640x480 --script tests/resize.json --rgb - >"$d/resized"
"$d/headless" --size 640x480 --script tests/resize.json --tree - >"$d/resized.tree"
"$d/headless" rgb right right right tab pageup tab right tab left >"$d/after"
tools/build-gallery.sh "$d/gallery"
"$d/gallery" rgb gallery down press press tap 374 334 >"$d/layers"
"$d/gallery" rgb gallery pagedown down down down down down down down down down press ctrl+shift+b >"$d/mixer"
"$d/gallery" tree gallery pagedown down down down down down down down down press ctrl+a Q space q >"$d/notes"
"$d/gallery" rgb gallery pagedown pagedown pagedown down down grab 520 232 move 605 402 release 648 481 >"$d/drag"
"$d/gallery" rgb colorpicker grab 310 185 move 290 164 release 290 164 >"$d/direct"
"$d/gallery" rgb2x colorpicker grab 310 185 move 290 164 release 290 164 >"$d/direct2x"
"$d/gallery" tree grapheme ctrl+a é space 雪 shift+left >"$d/grapheme"
"$d/gallery" tree forms ctrl+a J space a tab up >"$d/forms"
"$d/gallery" rgb transition press at 300 grab 300 180 move 400 180 release 550 180 >"$d/transition"
"$d/gallery" tree zoompan 1 ctrl+wheel 168 133 0 32 wheel 168 133 -32 0 >"$d/zoompan"
"$d/gallery" tree filetree ctrl+m shift+down ctrl+space >"$d/filetree"
"$d/gallery" tree menu move 495 367 shift+f10 >"$d/menu"
"$d/gallery" tree dialog press wheel 180 170 0 -32 >"$d/dialog"
"$d/gallery" tree diffview home grab 100 100 move 350 152 release 350 152 ctrl+c >"$d/diffview"
"$d/gallery" tree spreadsheet alt+right ctrl+end shift+up ctrl+shift+home >"$d/spreadsheet"
"$d/gallery" tree sortable down alt+down alt+down alt+up >"$d/sortable"
"$d/gallery" tree sidebar alt+down f2 ctrl+a A space p enter >"$d/sidebar"
"$d/gallery" tree richtext shift+left ctrl+b enter q >"$d/richtext"
"$d/gallery" tree codeedit shift+down ctrl+/ end shift+home ctrl+right ctrl+shift+right ctrl+backspace ctrl+delete ctrl+f p f3 shift+f3 >"$d/codeedit"
"$d/gallery" tree markdown enter right tap 33 126 tab space >"$d/markdown"
"$d/gallery" rgb store tap 648 376 >"$d/store"
"$d/gallery" tree board l space right pagedown down press >"$d/board"
"$d/gallery" tree checkbox tab shift+down shift+space >"$d/checkbox"
"$d/gallery" rgb rangepair grab 123 218 move 198 100 release 210 100 >"$d/rangepair"
"$d/gallery" --scene adaptive --size 296x368 --rgb - --script - >"$d/adaptive" <<'JSON'
[{"type":"key","name":"2"},{"type":"key","name":"tab"},{"type":"key","name":"press"},
 {"type":"key","name":"pagedown"},{"type":"tap","x":200,"y":200}]
JSON
# FamilyWild, empty address and display number, 18-byte name, 16-byte cookie.
head -c 16 /dev/urandom >"$d/cookie"
printf '\377\377\0\0\0\0\0\022MIT-MAGIC-COOKIE-1\0\020' >"$d/auth"
cat "$d/cookie" >>"$d/auth"
od -An -v -tx1 "$d/cookie" | tr -d ' \n' >"$d/hex"
"$server" -displayfd 1 -screen 0 2304x768x24 -noreset -nolisten tcp -auth "$d/auth" >"$d/number" 2>"$d/log" &
pid=$!
for i in {1..200}; do
    if [[ -s $d/number ]] || ! kill -0 "$pid" 2>/dev/null; then break; fi
    sleep 0.025
done
if [[ ! -s $d/number ]]; then cat "$d/log" >&2; exit 1; fi
socket=/tmp/.X11-unix/X$(cat "$d/number")
check_window() {
    local target=$1
    shift
    "$oil" build "${window[@]}" examples/window.oil -o "$d/app-$target" --target "$target"
    "$oil" build "${window[@]}" src/x11_wait.oil tests/display.oil tests/x11.oil -o "$d/check-$target" --target "$target"
    local status=0
    timeout 5 "$@" "$d/app-$target" "$socket" --cookie < /dev/null >"$d/empty" 2>"$d/error" || status=$?
    [[ $status == 2 && ! -s $d/empty ]]
    grep -q 'invalid X11 cookie' "$d/error"
    local run=(timeout 30 "$@" "$d/check-$target" "$socket")
    "${run[@]}" initial <"$d/hex" | cmp - "$d/before"
    "${run[@]}" cancel <"$d/hex" | cmp - "$d/before"
    "${run[@]}" drag <"$d/hex" | cmp - "$d/after"
    "${run[@]}" keys <"$d/hex" | cmp - "$d/after"
    "${run[@]}" drag tree <"$d/hex" | cmp - tests/slider-tree.json
    "${run[@]}" resize <"$d/hex" | cmp - "$d/resized"
    "${run[@]}" resize tree <"$d/hex" | cmp - "$d/resized.tree"
    "${run[@]}" wide <"$d/hex" >"$d/tiles"
    local bytes=$((2048*5*3))
    test "$(wc -c <"$d/tiles")" = "$((bytes*2))"
    head -c "$bytes" "$d/tiles" | cmp - <(tail -c "$bytes" "$d/tiles")
    tools/build-gallery.sh "$d/gallery-$target" "$target" window-test
    local gallery=(timeout 30 "$@" "$d/gallery-$target" "$socket")
    for scene in layers mixer notes drag direct direct2x grapheme forms transition adaptive \
                 spreadsheet sortable sidebar richtext codeedit markdown rangepair zoompan filetree menu dialog diffview store board checkbox; do
        "${gallery[@]}" "$scene" <"$d/hex" | cmp - "$d/$scene"
    done
    # Hover time is wall-clock dependent. Check the targets independently
    # of whether the card has reached its opening deadline.
    "${gallery[@]}" tooltip <"$d/hex" | python3 -c '
import json, sys
nodes = json.load(sys.stdin)["children"]
assert not nodes[1]["hovered"] and nodes[2]["hovered"]'
    echo "Verified $target gallery keyboard, pointer, shortcuts and text input"
    echo "Verified $target X11 window readback, input, cancellation and close"
    "$oil" build src/{surface,png,x11}.oil tests/{display,live}.oil -o "$d/peer-$target" --target "$target"
    local live="$d/gallery"
    if [[ $target != "$host" ]]; then
        live="$d/live-$target"
        tools/build-gallery.sh "$live" "$target"
    fi
    python3 tests/live.py "$socket" "$d/hex" "$d/gallery" "$live" "$d/peer-$target" "$@"
}
check_window "$host"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    check_window linux-arm64 "$QEMU_AARCH64"
fi
