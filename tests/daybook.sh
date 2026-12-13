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
sources=(src/{surface,utf8,semantics,dom,json}.oil
         examples/daybook/{model,document,index,actions,view}.oil src/dom_document.oil tests/daybook.oil)
"$OIL" check --json --all --checked "${sources[@]}"
"$OIL" build --checked "${sources[@]}" -o "$work/native" --target "$host"
"$work/native" > "$work/native.json"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$OIL" build --checked "${sources[@]}" -o "$work/arm64" --target linux-arm64
    "$QEMU_AARCH64" "$work/arm64" | cmp - "$work/native.json"
    if [[ -n ${OIL_ARM64:-} ]]; then
        "$QEMU_AARCH64" "$OIL_ARM64" build --checked "${sources[@]}" -o "$work/from-arm64"
        cmp "$work/arm64" "$work/from-arm64"
    fi
    echo "Matched native Daybook output on ARM64 under QEMU"
fi
tools/build-daybook.sh "$work/public"
node tests/daybook.mjs "$work/public" "$work/native.json"
if [[ -n ${PLAYWRIGHT_MODULE:-} || -n ${CHROMIUM:-} ]]; then
    node tests/daybook-browser.mjs "$work/public"
else
    echo "Set PLAYWRIGHT_MODULE or CHROMIUM to enable Daybook browser tests"
fi
