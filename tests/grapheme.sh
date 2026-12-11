#!/usr/bin/env bash
# Offline. See grapheme_unicode.py to independently regenerate the data.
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
core=(src/surface.oil src/utf8.oil src/grapheme_data.oil src/grapheme.oil)
scene=("${core[@]}" src/text.oil src/png.oil src/ui.oil src/widgets.oil examples/grapheme.oil)
read -ra replay < tests/grapheme.replay
echo 'd271f0555b7c5ba05dc530c1298f725efaf7281945f53a2d0ebcd2f79f9e0fca  tests/grapheme_breaks.txt' | sha256sum -c -
properties=02fdf01d84f636538d80a579a03cc27607303c09935beb5cdbab51a858d93780

reject() {
    local status=0
    "$@" >"$d/partial" 2>"$d/error" || status=$?
    if [[ $status != 2 || -s $d/partial ]]; then
        echo "Expected rejection before output from $*" >&2
        exit 1
    fi
}

check_target() {
    local target=$1
    shift
    local -a demo=("$@" "$d/$target-demo")
    "$oil" build "${core[@]}" tests/grapheme_conformance.oil -o "$d/$target-ucd" --target "$target"
    "$oil" build "${scene[@]}" tests/grapheme.oil -o "$d/$target-test" --target "$target"
    "$oil" build "${scene[@]}" examples/grapheme_main.oil -o "$d/$target-demo" --target "$target"
    "$@" "$d/$target-ucd" tests/grapheme_breaks.txt
    "$@" "$d/$target-ucd" | sha256sum | grep -q "^$properties "
    "$@" "$d/$target-test"
    echo "$target passed all 766 Unicode 17.0.0 cases, the full property hash and editor tests"

    for mode in tree rgb png; do
        "${demo[@]}" "$mode" >"$d/$target-before.$mode"
        "${demo[@]}" "$mode" "${replay[@]}" >"$d/$target-after.$mode"
        if cmp -s "$d/$target-before.$mode" "$d/$target-after.$mode"; then
            echo "Replay left $mode unchanged" >&2
            exit 1
        fi
        if [[ $target != "$host" ]]; then
            cmp "$d/$target-before.$mode" "$d/$host-before.$mode"
            cmp "$d/$target-after.$mode" "$d/$host-after.$mode"
        fi
    done
    test "$(wc -c <"$d/$target-after.rgb")" = "$((496 * 368 * 3))"
    grep -Fq '"boundaries":[0,1,2,3,6,12,20,35]' "$d/$target-before.tree"
    grep -Fq '"selection":[12,18]' "$d/$target-after.tree"
    grep -Fq '"boundaries":[0,1,2,3,6,12,18,33]' "$d/$target-after.tree"
    "${demo[@]}" tree trim | grep -Fq '"boundaries":[0,1,2,3,6,12]'
    "${demo[@]}" tree selectall type '👩🏽‍💻' left delete | grep -Fq '"boundaries":[0]'
    "${demo[@]}" tree selectall क ् ष 🇯 🇵 e ́ $'\r' $'\n' $'\t' '"' '\' >"$d/escaped"
    grep -Fq '"boundaries":[0,9,17,20,22,23,24,25]' "$d/escaped"
    if command -v jq >/dev/null; then
        jq -e '.children[0].value == "क्ष🇯🇵é\r\n\t\"\\"' "$d/escaped" >/dev/null
    fi
    reject "${demo[@]}" tree type
    reject "${demo[@]}" tree tap 23 66
    reject "${demo[@]}" tree selectall type $'x\xf0\x9f'
    reject "${demo[@]}" tree selectall type "$(printf '%0129d' 0)"
    echo "$target verified the replay, escaping, truncation and input rejection"
}

check_target "$host"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    check_target linux-arm64 "$QEMU_AARCH64"
    echo "Identical x64 and ARM64 trees, RGB and PNG before and after replay"
fi
