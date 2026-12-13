#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
source tools/oil-env.sh "$work" "$host"
files=(src/surface.oil src/utf8.oil src/semantics.oil src/dom.oil examples/trail/trail.oil tests/dom.oil)
"$OIL" check --json --all --checked "${files[@]}"
"$OIL" build --checked "${files[@]}" -o "$work/native" --target "$host"
"$work/native" > "$work/native.jsonl"
for case_name in overlap group host capacity newline; do
    code=0
    "$work/native" "$case_name" > "$work/bad" 2> "$work/error" || code=$?
    if [[ $code != 2 || -s $work/bad ]]; then
        echo "Expected construction failure for $case_name" >&2
        exit 1
    fi
done
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$OIL" build --checked "${files[@]}" -o "$work/arm64" --target linux-arm64
    "$QEMU_AARCH64" "$work/arm64" | cmp - "$work/native.jsonl"
    if [[ -n ${OIL_ARM64:-} ]]; then
        "$QEMU_AARCH64" "$OIL_ARM64" build --checked "${files[@]}" -o "$work/from-arm64"
        cmp "$work/arm64" "$work/from-arm64"
    fi
    echo "Matched ARM64 native output under QEMU"
fi
tools/build-controls.sh "$work/public"
node tests/dom.mjs "$work/public" "$work/native.jsonl"
if [[ -n ${PLAYWRIGHT_MODULE:-} || -n ${CHROMIUM:-} ]]; then
    node tests/dom-browser.mjs "$work/public"
else
    echo "Set PLAYWRIGHT_MODULE or CHROMIUM to enable browser tests"
fi
