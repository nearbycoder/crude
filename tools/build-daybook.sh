#!/usr/bin/env bash
# Build the checked Daybook module and a self-contained offline page.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 1 ]]; then echo "Usage: tools/build-daybook.sh NEW_DIRECTORY" >&2; exit 1; fi
out=$1
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
source tools/oil-env.sh "$work" "$host"
compiler=("$OIL_HOME"/bootstrap/targets/wasm/{source,binary,compile}.oil)
sources=(src/{surface,utf8,semantics,dom,json}.oil
         examples/daybook/{model,document,index,actions,view}.oil src/dom_document.oil examples/daybook/main.oil)
"$OIL" check --json --all --checked "${sources[@]}"
"$OIL" check --json --all --checked "${compiler[@]}"
"$OIL" build --checked "${compiler[@]}" -o "$work/oil-wasm"
"$work/oil-wasm" --runtime --locations "${sources[@]}" -o "$work/daybook.wasm"
python3 examples/daybook/pack.py "$work/daybook.wasm" "$work/index.html"
mkdir -- "$out"
cp -- "$work"/{index.html,daybook.wasm} src/{dom,dom_document}.mjs examples/daybook/daybook.mjs "$out/"
