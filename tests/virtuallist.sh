#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
oil=${OIL:-../oil/bootstrap/seeds/oil-$host}
d=$(mktemp -d tests/virtuallist.XXXXXX)
trap 'rm -rf "$d"' EXIT
logic=(src/surface.oil src/virtuallist.oil tests/virtuallist.oil)
example=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/virtuallist.oil examples/virtuallist.oil examples/history.oil)

build() {
    "$oil" build "${logic[@]}" -o "$d/test-$1" --target "$1"
    "$oil" build "${example[@]}" -o "$d/list-$1" --target "$1"
}

reject() {
    local status=0
    "$@" >"$d/partial" 2>"$d/error" || status=$?
    if [[ $status != 2 || -s $d/partial ]]; then
        echo "Expected rejection before output from $*" >&2
        exit 1
    fi
}

check_model() {
    "$@"
    for bad in capacity overflow gap viewport unfinished duplicate key zero height full finished index; do
        reject "$@" "$bad"
    done
}

build "$host"
check_model "$d/test-$host"
demo="$d/list-$host"
"$demo" tree >"$d/initial"
grep -Fq '"count":1000000,"extent":48428568,"offset":0' "$d/initial"
grep -Fq '"visible":[0,8],"window":[0,21]' "$d/initial"
test "$(grep -o '"role":"option"' "$d/initial" | wc -l)" = 21
"$demo" tree center 500000 >"$d/middle"
grep -Fq '"visible":[499995,500003],"window":[499981,500017],"focusedKey":1,"selectedKey":1' "$d/middle"
test "$(grep -o '"role":"option"' "$d/middle" | wc -l)" = 36
"$demo" tree scroll 24214076 | cmp - "$d/middle"
"$demo" tree go 5 enter failed >"$d/hidden"
grep -Fq '"count":142857' "$d/hidden"
grep -Fq '"selectedKey":5' "$d/hidden"
if grep -Fq '"selected":true' "$d/hidden"; then exit 1; fi
restore=(go 5 enter failed all reverse reveal 5)
"$demo" tree "${restore[@]}" >"$d/restored"
grep -Fq '"index":999995,"key":5' "$d/restored"
grep -Fq '"visible":true,"focused":false,"selected":true' "$d/restored"

keys=(end up enter up)
jump=(go 1000000 up enter up overscan 0)
"$demo" tree "${keys[@]}" overscan 0 | cmp - tests/virtuallist.json
"$demo" tree "${jump[@]}" | cmp - tests/virtuallist.json
for mode in rgb png; do
    "$demo" "$mode" "${keys[@]}" >"$d/$mode"
    "$demo" "$mode" "${jump[@]}" | cmp - "$d/$mode"
done
test "$(wc -c <"$d/rgb")" = "$((560 * 480 * 3))"
"$demo" rgb >"$d/start.rgb"
if cmp -s "$d/start.rgb" "$d/rgb"; then exit 1; fi
# The partially hidden row and its text must move under a fixed header.
"$demo" rgb scroll 17 >"$d/scrolled.rgb"
cmp -n "$((76 * 560 * 3))" "$d/start.rgb" "$d/scrolled.rgb"
for y in 76 80 95 255 394; do
    cmp -n "$((530 * 3))" "$d/start.rgb" "$d/scrolled.rgb" \
        "$(((y + 17) * 560 * 3))" "$((y * 560 * 3))"
done
for action in 'bad' 'go' 'go 0' 'reveal 1000001' 'failed center 5' 'scroll -1' 'overscan 4294967296'; do
    read -r -a args <<<"$action"
    reject "$demo" tree "${args[@]}"
done

if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    build linux-arm64
    check_model "$QEMU_AARCH64" "$d/test-linux-arm64"
    arm=("$QEMU_AARCH64" "$d/list-linux-arm64")
    "${arm[@]}" tree center 500000 | cmp - "$d/middle"
    "${arm[@]}" tree "${restore[@]}" | cmp - "$d/restored"
    "${arm[@]}" tree "${jump[@]}" | cmp - tests/virtuallist.json
    for mode in rgb png; do
        "${arm[@]}" "$mode" "${jump[@]}" | cmp - "$d/$mode"
    done
    echo "Identical x64 and ARM64 virtual list trees, RGB and PNG"
fi
echo "Verified virtual list geometry, key lookup, navigation and selection"
