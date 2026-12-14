#!/usr/bin/env bash
# Build the registry for the host, then link all the examples for the target.
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
if [[ $host == macos-arm64 ]]; then
    echo "The full gallery uses Linux sockets and X11. Try tools/build-hd.sh console out/console or tools/build-daybook.sh out/daybook on macOS." >&2
    exit 1
fi
if (( $# < 1 || $# > 3 )); then
    echo "Usage: $0 OUTPUT [TARGET [window-test]]" >&2
    exit 1
fi
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
oil=$OIL
mapfile -t scenes <examples/scenes.txt
"$oil" build tools/registry.oil -o "$d/registry" --target "$host"
# Optional entry points use the same declaration style as the six required
# hooks. Register them at build time so Oil checks each call signature.
hooks=()
for scene in "${scenes[@]}"; do
    mask=
    while IFS= read -r line; do
        case "$line" in
            "fn ${scene}_scene_pointer("*) mask+=p ;;
            "fn ${scene}_scene_text("*) mask+=t ;;
            "fn ${scene}_scene_hover("*) mask+=h ;;
            "fn ${scene}_scene_wheel("*) mask+=w ;;
            "fn ${scene}_scene_magnify("*) mask+=m ;;
        esac
    done <"examples/$scene.oil"
    hooks+=("$mask")
done
"$d/registry" "${scenes[@]}" -- "${hooks[@]}" >"$d/dispatch.oil"
tools/density.sh >"$d/grid.oil"
files=("$d/grid.oil" src/density.oil src/ui.oil src/widgets.oil
       src/list.oil src/slider.oil src/hd_font.oil src/hd.oil src/script.oil src/x11.oil
       src/inflate.oil src/image.oil src/strip.oil src/trace.oil)
fixed=${OIL_HOME:-../oil}/bootstrap/lib/fixed
files+=("$fixed/fixed.oil" "$fixed/decimal.oil")
for scene in "${scenes[@]}"; do
    if [[ $scene == grapheme ]]; then files+=(src/grapheme_data.oil); fi
    files+=("src/$scene.oil" "examples/$scene.oil")
done
files+=(src/json.oil "$d/dispatch.oil" examples/gallery.oil examples/gallery_gestures.oil
        examples/gallery_pointer.oil
        examples/gallery_trace.oil examples/gallery_strip.oil examples/gallery_text.oil
        examples/gallery_input.oil examples/gallery_window.oil)
case ${3:-} in
    '') files+=(src/inspect.oil src/inspect_find.oil src/inspect_diff.oil examples/gallery_snap.oil
               examples/gallery_inspect.oil examples/gallery_live.oil examples/gallery_main.oil) ;;
    window-test) files+=(tests/display.oil tests/gallery_x11.oil) ;;
    *) exit 1 ;;
esac
if ! "$oil" build "${files[@]}" -o "$1" --target "${2:-$host}"; then
    "$oil" check --json "${files[@]}" >&2
    exit 1
fi
