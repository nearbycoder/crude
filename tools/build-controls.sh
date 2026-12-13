#!/usr/bin/env bash
# Build Trailbook by default, or supply your own Oil callbacks after DIR.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${1:?Usage: tools/build-controls.sh NEW_DIRECTORY [APP.oil ...]}
shift
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
source tools/oil-env.sh "$work" "$host"
app=("$@")
if (( $# == 0 )); then app=(examples/trail/trail.oil); fi
sources=(src/surface.oil src/utf8.oil src/semantics.oil src/dom.oil "${app[@]}" src/dom_host.oil)
compiler=("$OIL_HOME"/bootstrap/targets/wasm/{source,binary,compile}.oil)
"$OIL" check --json --all --checked "${sources[@]}"
"$OIL" check --json --all --checked "${compiler[@]}"
"$OIL" build --checked "${compiler[@]}" -o "$work/oil-wasm"
"$work/oil-wasm" --runtime --locations "${sources[@]}" -o "$work/controls.wasm"
mkdir -- "$out"
cp "$work/controls.wasm" src/dom.{mjs,css} "$out/"
if (( $# == 0 )); then cp examples/trail/{index.html,trail.css,trail.mjs} "$out/"; fi
