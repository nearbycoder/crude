#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
oil=$OIL
lib=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/list.oil src/slider.oil)
mapfile -t scenes <examples/scenes.txt
tools/build-gallery.sh "$d/app" "$host"
app=$d/app
arm=()
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    tools/build-gallery.sh "$d/arm" linux-arm64
    arm=("$QEMU_AARCH64" "$d/arm")
    if [[ -n ${OIL_ARM64:-} ]]; then
        printf '%s\n' '#!/usr/bin/env bash' 'exec "$QEMU_AARCH64" "$OIL_ARM64" "$@"' >"$d/arm-oil"
        chmod +x "$d/arm-oil"
        OIL="$d/arm-oil" tools/build-gallery.sh "$d/from-arm-x64" linux-x64
        OIL="$d/arm-oil" tools/build-gallery.sh "$d/from-arm-arm64" linux-arm64
        cmp "$d/app" "$d/from-arm-x64"
        cmp "$d/arm" "$d/from-arm-arm64"
        echo "Identical x64 and ARM64 gallery executables from both Oil seeds"
    fi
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
    extra=()
    scale=1
    if grep -Fxq "$scene" examples/highres.txt; then
        extra=(src/hd_font.oil src/hd.oil)
        scale=2
    fi
    if [[ $scene == grapheme ]]; then extra=(src/utf8.oil src/grapheme_data.oil); fi
    if [[ $scene == richtext ]]; then extra=(src/utf8.oil src/grapheme_data.oil src/grapheme.oil); fi
    if [[ $scene == diffview ]]; then extra=(src/utf8.oil); fi
    if [[ $scene == sidebar || $scene == numberfield ]]; then extra=(src/editor.oil); fi
    if [[ $scene == precision || $scene == rangepair ]]; then
        fixed=${OIL_HOME:-../oil}/bootstrap/lib/fixed
        extra=("$fixed/fixed.oil" "$fixed/decimal.oil")
    fi
    files=("${lib[@]}" "${extra[@]}" "src/$scene.oil" "examples/$scene.oil" "tests/$scene.oil")
    "$oil" build "${files[@]}" -o "$d/$scene.test" --target "$host"
    "$d/$scene.test" >/dev/null
    if (( ${#arm[@]} )); then
        "$oil" build "${files[@]}" -o "$d/$scene.arm" --target linux-arm64
        "$QEMU_AARCH64" "$d/$scene.arm" >/dev/null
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
        test "$(wc -c <"$d/$frame.rgb")" = "$((496*368*3*scale*scale))"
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

# Open an asset without consuming scripted stdin, then compare the result
# with the RGB comparison tool. Check a full browser round trip too.
image_args=(--scene bitmap --image examples/slider.png --script -)
events='[{"type":"tap","x":200,"y":155}]'
"$app" "${image_args[@]}" --tree - <<<"$events" >"$d/imported"
grep -Fq '"zoom":2,"source":[71,78,248,184]' "$d/imported"
"$app" "${image_args[@]}" --rgb - <<<"$events" >"$d/zoom"
"$app" --scene bitmap --image examples/slider.png --rgb - >"$d/import"
"$app" --scene gallery --image examples/slider.png --tree - >"$d/first"
grep -Fq '"label":"Imported image"' "$d/first"
reject --scene vector --image examples/slider.png --tree -
reject --scene bitmap --image tests/gallery.sh --snap "$d/invalid.png"
reject --scene bitmap --image "$d/missing" --snap "$d/invalid.png"
reject --scene bitmap --script "$d/missing" --snap "$d/invalid.png"
"$oil" build src/surface.oil src/png.oil src/bitmap.oil src/inflate.oil src/image.oil tests/image.oil -o "$d/load" --target "$host"
"$d/load" examples/gallery.png | cmp - <("$app" rgb gallery pagedown pagedown down down down down)
"$oil" build src/surface.oil src/pixeldiff.oil examples/pixeldiff.oil -o "$d/compare" --target "$host"
diff_status=0
"$d/compare" --size 496x368 "$d/import" "$d/zoom" >"$d/delta" || diff_status=$?
test "$diff_status" = 1
grep -Fq '"status":"different"' "$d/delta"
if (( ${#arm[@]} )); then
    "${arm[@]}" "${image_args[@]}" --rgb - <<<"$events" >"$d/zoom.arm"
    "$d/compare" --size 496x368 "$d/zoom" "$d/zoom.arm" | grep -Fq '"status":"match"'
fi
"$app" tree semantics press tap 208 162 right >"$d/control"
grep -Fq '"range":[45,0,100,5]' "$d/control"
"$app" tree semantics press tab right right right right | cmp - "$d/control"
reject tree semantics tap 180 241
echo "Verified gallery PNG import, scripted zoom, RGB comparisons and accessibility actions"
python3 tests/strip.py "$app" "${arm[@]}"

# Keep one captured pointer from press through release, crossing row and
# preview boundaries. An Escape or a cancellation must restore the value.
"$app" tree precision set -4.4 >"$d/decimal"
grep -Fq '"range":[-4.375,-24,12,0.125]' "$d/decimal"
"$app" tree precision grab 242 144 move 480 500 escape | cmp - <("$app" tree precision)
"$app" denied precision grab 242 144 move 480 500 release 250 85 set 7 | cmp - <("$app" tree precision)
"$app" tree button grab 72 290 move 4 6 release 4 6 | cmp - <("$app" tree button)
"$app" tree button grab 72 290 release 72 290 | cmp - <("$app" tree button press)
"$app" tree split grab 174 166 move 245 300 escape | cmp - <("$app" tree split)
"$app" tree scroll grab 464 73 move 464 265 escape | cmp - <("$app" tree scroll)
"$app" tree colorpicker grab 310 185 move 290 164 escape | cmp - <("$app" tree colorpicker)
pointer='[{"type":"down","x":242,"y":144},{"type":"move","x":498,"y":512},{"type":"cancel"}]'
"$app" --scene precision --script - --tree - <<<"$pointer" | cmp - <("$app" tree precision)
path='[{"type":"drag","x":248,"y":144,"dx":100,"dur":0.4}]'
"$app" --scene precision --script - --at 0.2 --tree - <<<"$path" | cmp - <("$app" tree precision grab 248 144 move 298 144)
"$app" --scene precision --script - --tree - <<<"$path" | cmp - <("$app" tree precision grab 248 144 release 348 144)
reject tree precision move 1 2
reject tree precision release 1 2
reject tree precision set -1.1234567
reject tree precision grab 242 144 tab
reject --scene precision --script - --snap "$d/invalid.png" <<<'[{"type":"drag","x":248,"y":144},{"t":0.1,"type":"key","name":"left"}]'
echo "Verified signed decimals, live pointer routing, timed drags and cancellation"
python3 tests/trace.py "$app" "${arm[@]}"
"$app" --scene editor --script - --tree - <<<'[{"type":"type","text":"\u0041\/\\\""}]' |
    cmp - <("$app" tree editor A / '\' '"')
for escaped in '\uD800' '\uDC00' '\uDA09\u0041' '\u0000' '\q' '\u1fff\uZ000'; do
    reject --scene editor --script - --at 0 --tree - <<<"[{\"type\":\"type\",\"text\":\"$escaped\",\"t\":1}]"
done
reject window /tmp/unused --scene button --scene editor
reject window /tmp/unused --scene vector --image examples/slider.png

# Pasting is a single edit, regardless of text that resembles a command.
for scene in grapheme forms editor; do
    "$app" tree "$scene" ctrl+a paste "home end" >"$d/pasted"
    "$app" --scene "$scene" --script - --tree - <<<'[{"type":"shortcut","chord":"Ctrl+A"},{"type":"paste","text":"home end"}]' | cmp - "$d/pasted"
    "$app" --scene "$scene" --script - --tree - <<<'[{"type":"key","name":"Ctrl+A"},{"paste":"home\u0020end"}]' | cmp - "$d/pasted"
    "$app" denied "$scene" paste ABC | cmp - <("$app" tree "$scene")
done
steps='[{"type":"key","name":"Ctrl+A"},{"type":"type","text":"\u00e9\u96ea\ud83c\udf12"}]'
"$app" --scene grapheme --script - --tree - --at 0.035 <<<"$steps" | cmp - <("$app" tree grapheme ctrl+a é 雪)
"$app" --scene grapheme --script - --tree - <<<"$steps" | cmp - <("$app" tree grapheme ctrl+a paste é雪🌒)
"$app" --scene grapheme --script - --tree - <<<'[{"type":"key","name":"Ctrl+A"},{"paste":"e\u0301🇯🇵👩🏽‍💻\r\n"}]' >"$d/clusters"
grep -Fq '"boundaries":[0,3,11,26,28]' "$d/clusters"
if (( ${#arm[@]} )); then
    "${arm[@]}" --scene grapheme --script - --tree - <<<"$steps" | cmp - <("$app" tree grapheme ctrl+a paste é雪🌒)
fi
reject tree forms ctrl+a paste "12345678901234567890"
reject tree grapheme paste
reject tree grapheme paste "$(printf '%0129d' 0)"
reject --scene grapheme --script - --tree - <<<'[{"type":"paste","text":"a","every":0.2}]'
reject --scene grapheme --script - --tree - <<<'[{"type":"paste","text":"a","paste":"b"}]'
reject --scene grapheme --script - --tree - <<<$'[{"paste":"\300\200"}]'
reject --scene grapheme --script - --tree - <<<$'[{"paste":"\355\240\200"}]'
reject --scene grapheme --script - --tree - <<<$'[{"paste":"\360\237"}]'
echo "Verified UTF-8 typing, grapheme boundaries and atomic text paste"

for bad in 239x180 240x179 2049x180 240x2017 300x40x; do
    reject --scene adaptive --size "$bad" --tree -
done
"$app" --scene adaptive --size 447x272 --tree - | grep -Fq '"layout":"stack"'
"$app" --scene adaptive --size 448x272 --tree - | grep -Fq '"layout":"split"'
"$app" --scene adaptive --size 240x180 --trace - --frames 2 | grep -Fq '"dirtyPx":[0,0,240,180]'
"$app" --scene adaptive --size 296x368 --frames 1 --strip - | cmp - <("$app" --scene adaptive --size 296x368 --snap -)
echo "Verified adaptive layout breakpoints, capture size and limits"

json_files=(src/surface.oil src/utf8.oil src/json.oil tests/json.oil)
"$oil" build "${json_files[@]}" -o "$d/json" --target "$host"
"$d/json"
if (( ${#arm[@]} )); then
    "$oil" build "${json_files[@]}" -o "$d/json-arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/json-arm"
fi
hd=(src/surface.oil src/hd_font.oil src/hd.oil tests/hd.oil)
"$oil" build "${hd[@]}" -o "$d/hd" --target "$host"
"$d/hd"
if (( ${#arm[@]} )); then
    "$oil" build "${hd[@]}" -o "$d/hd-arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/hd-arm"
fi
python3 tests/hd.py "$app" "${arm[@]}"
tests/standalone-hd.sh
python3 tests/inspector.py "$app" "${arm[@]}"
python3 tests/scene_input.py "$app" "${arm[@]}"
python3 tests/gestures.py "$app" "${arm[@]}"
