#!/usr/bin/env bash
# Build a standalone example with 2x output and unchanged event coordinates.
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
if (( $# < 2 || $# > 3 )); then
    echo "Usage: $0 EXAMPLE OUTPUT [TARGET]" >&2
    exit 1
fi
target=${3:-$host}
case $target in
    linux-x64|linux-arm64|macos-arm64) ;;
    *) echo "Expected linux-x64, linux-arm64 or macos-arm64" >&2; exit 1 ;;
esac
if [[ $1 == window && $target == macos-arm64 ]]; then
    echo "The X11 window needs a Linux target. Try the headless console on macOS." >&2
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
# The Linux compiler selects an ELF target with a flag. The Mac compiler
# always emits a signed ARM64 Mach-O. Build a host-native driver to cross OSes.
compiler=$OIL
if [[ $target == macos-arm64 ]]; then
    if [[ $host != macos-arm64 ]]; then
        OIL_SEED="$OIL" "$OIL_HOME/bootstrap/targets/macos/rebuild.sh" "$d/mac"
        cmp "$OIL_HOME/bootstrap/seeds/oil-macos-arm64" "$d/mac/oil-macos"
        compiler="$d/mac/oil-cross"
    fi
    "$compiler" build "${files[@]}" -o "$2"
else
    if [[ $host == macos-arm64 ]]; then
        "$OIL" build "$OIL_HOME/bootstrap/oil.oil" -o "$d/linux-cross"
        compiler="$d/linux-cross"
    fi
    "$compiler" build "${files[@]}" -o "$2" --target "$target"
fi
