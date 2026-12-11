#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
oil=${OIL:-../oil/bootstrap/seeds/oil-$host}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
lib=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/list.oil src/slider.oil)
mapfile -t scenes <examples/scenes.txt
tools/build-gallery.sh "$d/app" "$host"
app=$d/app
arm=()
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    tools/build-gallery.sh "$d/arm" linux-arm64
    arm=("$QEMU_AARCH64" "$d/arm")
fi
reject() {
    local status=0
    "$app" "$@" >"$d/partial" 2>"$d/error" || status=$?
    if [[ $status != 2 || -s $d/partial || -e $d/invalid.png ]]; then
        echo "Expected rejection before output from $*" >&2
        exit 1
    fi
}
"$app" --list-scenes | cmp - examples/scenes.txt
"$app" --list-scenes --json >"$d/scenes.json"
if command -v jq >/dev/null; then
    jq -er '.[]' "$d/scenes.json" | cmp - examples/scenes.txt
fi
steps=()
for scene in "${scenes[@]}"; do
    files=("${lib[@]}" "src/$scene.oil" "examples/$scene.oil" "tests/$scene.oil")
    "$oil" build "${files[@]}" -o "$d/$scene.test" --target "$host"
    "$d/$scene.test"
    if (( ${#arm[@]} )); then
        "$oil" build "${files[@]}" -o "$d/$scene.arm" --target linux-arm64
        "$QEMU_AARCH64" "$d/$scene.arm"
    fi
    read -ra replay <"tests/$scene.replay"
    times=()
    for i in "${!replay[@]}"; do
        if [[ ${replay[i]} == at ]]; then times+=(at "${replay[i+1]}"); fi
    done
    "$app" tree "$scene" "${times[@]}" >"$d/time"
    "$app" denied "$scene" "${replay[@]}" | cmp - "$d/time"
    "$app" paint-tree "$scene" "${replay[@]}" >"$d/paint"
    for mode in tree rgb; do
        "$app" "$mode" "$scene" >"$d/before.$mode"
        "$app" "$mode" "$scene" "${replay[@]}" >"$d/after.$mode"
        if cmp -s "$d/before.$mode" "$d/after.$mode"; then
            echo "$scene replay left $mode unchanged" >&2
            exit 1
        fi
        if (( ${#arm[@]} )); then
            "${arm[@]}" "$mode" "$scene" | cmp - "$d/before.$mode"
            "${arm[@]}" "$mode" "$scene" "${replay[@]}" | cmp - "$d/after.$mode"
        fi
    done
    cmp "$d/paint" "$d/after.tree"
    for frame in before after; do
        test "$(wc -c <"$d/$frame.rgb")" = "$((496*368*3))"
        test "$(wc -l <"$d/$frame.tree")" = 1
    done
    # Visit each scene through the sidebar, carrying the previous workspace.
    "$app" tree gallery "${steps[@]}" >"$d/composed"
    if command -v jq >/dev/null; then
        jq -e '.role | length > 0' "$d/before.tree" "$d/after.tree" >/dev/null
        jq -e --arg scene "$scene" --slurpfile expected "$d/before.tree" '
            ([.children[0].children[] | select(.selected) | .label] == [$scene]) and
            (.children[-1].children == $expected)' "$d/composed" >/dev/null
    fi
    steps+=(down)
done
echo "Verified ${#scenes[@]} gallery modules, trees, denied actions and RGB replays"
if (( ${#arm[@]} )); then
    echo "Identical x64 and ARM64 gallery scenes before and after replay"
    "${arm[@]}" png gallery pagedown pagedown | cmp - <("$app" png gallery pagedown pagedown)
fi
"$app" png gallery pagedown pagedown down down down down | cmp - examples/gallery.png
"$app" rgb gallery >"$d/home"
test "$(wc -c <"$d/home")" = "$((800*512*3))"
"$app" rgb gallery press press f1 end home | cmp - "$d/home"
"$app" rgb gallery down press press tap 374 334 | cmp - <("$app" rgb gallery tap 33 139 press press tap 374 334)
"$app" --scene motion --at 1.675 --snap - | cmp - <("$app" png motion at 1675)
"$app" --tree - --scene motion --script examples/motion.json | cmp - <("$app" tree motion tap 224 300 at 1675 press)
"$app" --scene motion --at 0.75 --script examples/motion.json --rgb - | cmp - <("$app" rgb motion tap 224 300 at 750)
"$app" --scene editor --script - --at 0.07 --tree - <<<'[{"type":"type","text":"Big Sky"}]' |
    cmp - <("$app" tree editor B at 35 i at 70 g)
"$app" --scene editor --script - --a11y - <<<'[{"type":"type","text":"Q q","every":0.1}]' |
    cmp - <("$app" tree editor Q at 100 space at 200 q)
"$app" --scene shortcuts --script - --tree - <<<'[{"type":"shortcut","chord":"Ctrl+Shift+B"}]' |
    cmp - <("$app" tree shortcuts ctrl+shift+b)
(umask 022; "$app" --scene vector --snap "$d/fox.png")
test "$(stat -c %a "$d/fox.png")" = 644
reject --scene vector --snap "$d/fox.png"
"$app" png vector | cmp - "$d/fox.png"
if (( ${#arm[@]} )); then
    "${arm[@]}" --script examples/motion.json --scene motion --snap - |
        cmp - <("$app" png motion tap 224 300 at 1675 press)
    "${arm[@]}" --scene editor --script - --at 0.07 --tree - <<<'[{"type":"type","text":"Big Sky"}]' |
        cmp - <("$app" tree editor B at 35 i at 70 g)
fi
reject tree unknown
reject tree motion at 900 at 15
reject tree flex tap 10
reject png button bad
reject --list-scenes --other
reject --scene radio --scene button --tree -
reject --scene radio --size 1x1 --tree -
for bad in '[{"type":"type","name":"a"}]' '[{"type":"type","text":"ab","every":1},{"type":"key","name":"left","t":0.1}]' \
    '[{"type":"key","name":"typo"}]' '[{"type":"tap","x":2}]' '[{"x":1,"y":1,"dur":1}]' \
    '[{"type":"type","text":"abc","t":86400}]' '[{"type":"type","text":"abc","every":0.0001}]' \
    '[{"type":"type","text":"abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz"}]'; do
    reject --scene editor --snap "$d/invalid.png" --script - <<<"$bad"
done
echo "Verified gallery navigation, timed text, shortcuts, snapshot permissions and script rejection"
