#!/usr/bin/env bash
# Keep the small, freestanding surface/text/png build usable on its own.
# Give its entry points internal names when linking the 2x implementation.
set -euo pipefail
cd "$(dirname "$0")/.."
sed -E 's/^fn (surface|set_cell|panel|circle|letter|text|png|raw_rgb|styled_letter|raster_scale|raster_read|raster_write)\(/fn grid_\1(/' \
    src/surface.oil src/text.oil src/png.oil
