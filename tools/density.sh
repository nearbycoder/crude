#!/usr/bin/env bash
# Keep the small, freestanding surface/text/png build usable on its own.
# Give its entry points internal names when linking the 2x implementation.
set -euo pipefail
cd "$(dirname "$0")/.."
# Browser modules expose their pixel memory directly. Keep the native
# PNG encoder, RGB writer and their 2x entry points out of those bundles.
inputs=(src/surface.oil src/text.oil)
if [[ ${1:-} != --web ]]; then inputs+=(src/png.oil); fi
sed -E 's/^fn (surface|set_cell|panel|circle|letter|text|png|raw_rgb|styled_letter|raster_scale|raster_read|raster_write)\(/fn grid_\1(/' \
    "${inputs[@]}"
if [[ ${1:-} == --web ]]; then
    sed '/^fn png()/,$d' src/density.oil
fi
