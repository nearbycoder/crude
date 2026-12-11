# Bitmap placement

[Bitmap](../src/bitmap.oil) samples caller-owned RGB cells into the active
Crude surface. The placement modes follow
[Rune's SurfaceFit and SurfacePlace](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-image/src/place.rs)
with a centred anchor and nearest-neighbour filtering.

| Mode | Placement |
| --- | --- |
| `"fit"` | Preserve aspect ratio, show the whole crop and leave spare pixels unchanged. |
| `"fill"` | Preserve aspect ratio and crop the overflow to cover the box. |
| `"stretch"` | Scale each axis independently to fill the box. |
| `"native"` | Use one surface pixel per source pixel and centre the crop in the box. |

Each cell holds one `rgb(r, g, b)` value. Rows run left to right, top to
bottom. `base` is the first cell, `length` counts cells and `stride` is
the row width in cells. Provide whole rows. The caller must reserve the
buffer independently of UI, output and other application state. The
renderer rejects overlap with the active framebuffer and its size cells.

- `bitmap_draw(base, length, stride, x, y, w, h, mode)` draws the whole buffer.
- `bitmap_blit(base, length, stride, sx, sy, sw, sh, x, y, w, h, mode)`
  restricts the source to a rectangle before placement.
- `bitmap_clip` accepts the same arguments as `bitmap_blit` followed by
  `cx, cy, cw, ch` in surface coordinates. Only pixels inside the clip,
  surface and destination box change. Sampling stays fixed.
- `bitmap_source(px, py, sw, sh, w, h, mode)` returns `ok(index)` for the
  source pixel under a box-local point. The index is relative to the
  crop with row width `sw`. A miss, including a letterbox, returns
  `err(2)`. Bad dimensions or mode return `err(3)`. Apply any separate
  clipping to hits yourself.

Coordinates are unsigned with exclusive right and bottom edges. Buffer,
crop and box dimensions must be 1–8192 per side and the crop must lie
inside the buffer. Draw calls return false before painting invalid input.
A fully clipped draw succeeds. Fit rounds the scaled dimension to the
nearest pixel, minimum one. Odd padding or native overflow puts the extra
pixel on the top or left. Sampling uses pixel centres. Only the low 24
bits are copied. There is no alpha blending, decoding, tiling or smoothing.

For external PNGs, see [image loading](image.md).

## Fire lookout

The [example](../examples/bitmap.oil) generates its 112 × 68 landscape in
Oil once at setup. Use `left` and `right` or tap a mode to change placement.
Tap the picture to zoom 2× around a point, or use `press` for the centre.
Repeat either action to show the full source. The [replay](../tests/bitmap.replay)
switches to Fit and zooms in on the tower. The [tests](../tests/bitmap.oil)
check source lookup, exact pixels, clipped scaling, invalid buffers,
permission denial and zoom bounds.
