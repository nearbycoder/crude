#!/usr/bin/env bash
# Build a standalone example with 2x output and unchanged event coordinates.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
if (( $# < 2 || $# > 3 )); then
    echo "Usage: $0 EXAMPLE OUTPUT [TARGET]" >&2
    exit 1
fi
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
tools/density.sh >"$d/grid.oil"
files=("$d/grid.oil" src/{density,hd_font,hd,ui,widgets,list,slider}.oil)
case $1 in
    list|console) files+=("examples/$1.oil") ;;
    slider) files+=(src/script.oil examples/{playback,slider}.oil) ;;
    window) files+=(src/{x11,x11_controls}.oil examples/{playback,window_loop,window}.oil) ;;
    studio) files+=(src/semantics.oil examples/{semantics,studio}.oil) ;;
    history) files+=(src/virtuallist.oil examples/{virtuallist,history}.oil) ;;
    adaptive) files+=(src/adaptive.oil examples/{adaptive,adaptive_main}.oil) ;;
    grapheme) files+=(src/{utf8,grapheme_data,grapheme}.oil examples/{grapheme,grapheme_main}.oil) ;;
    *) echo "Expected list, console, slider, window, studio, history, adaptive or grapheme" >&2; exit 1 ;;
esac
"$OIL" build "${files[@]}" -o "$2" --target "${3:-$host}"
