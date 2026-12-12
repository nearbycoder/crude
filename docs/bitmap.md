# Bitmap placement

[Bitmap](../src/bitmap.oil) samples caller-owned RGB cells into the active
Crude surface. The placement modes follow
[Rune's SurfaceFit and SurfacePlace](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-image/src/place.rs)
with a centred anchor and nearest-neighbour filtering by default.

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
bits are used.

## Sampling and placement options

Pass `bitmap_options(mode, ax, ay, linear)` in place of the mode to
`bitmap_render` (same other arguments as `bitmap_clip`) and
`bitmap_lookup` (same other arguments as `bitmap_source`). Both use
the same pixel centres. Lookup returns the containing texel even when
four texels contribute to the colour. Invalid options reject the draw
or return `err(3)` on lookup.

| Mode | Meaning of `ax` and `ay` |
| --- | --- |
| Fit, Fill, Stretch, Native | Independent anchors for spare space or cropped overflow. Use 0 for start, 1 for centre or 2 for end. Stretch has no spare space. |
| `"tile"` | Width and height per copy, each 1–8192. Repeats from the box origin, clipping partial copies. |
| `"mirror"` | Same tile size. Odd columns reflect horizontally and odd rows vertically. |
| `"nine"` | Left/right and top/bottom insets in pixels. Corners keep their original size, edges scale along one axis and the centre scales along both. Leave at least one centre pixel per axis in both crop and box. Zero insets give Stretch. |

```oil
let style = bitmap_options("mirror", 140, 85, true);
ensure(bitmap_render(base, length, stride, sx, sy, sw, sh, x, y, w, h,
    style, 0, 0, width(), height()), "invalid bitmap")
```

Set `linear` to true for bilinear filtering in encoded RGB with 16.16
coordinates. Repeat blends across opposite edges. Mirror clamps at each
turn, and nine-slice clamps within each patch. The filter and wrap modes
draw on [Rune's image builders](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/visuals/image.rs).
Crude uses integer boxes, top-left tile origins and a single opaque source
level. It omits mipmaps, alpha blending and Extend wrapping. Nine-slice
is a Crude placement option.

For external PNGs, see [image loading](image.md).

## Fire lookout

The [example](../examples/bitmap.oil) generates its 112 × 68 landscape in
Oil once at setup. Use `left` and `right` or tap a mode to change placement.
Tap the picture to zoom 2× around a point, or use `press` for the centre.
Repeat either action to show the full source. The [replay](../tests/bitmap.replay)
switches to Fit and zooms in on the tower. The [tests](../tests/bitmap.oil)
check source lookup, exact pixels, clipped scaling, invalid buffers,
permission denial and zoom bounds.

Hover over the five colour swatches for shortcuts or tap them to toggle
the tools below. An underline marks each active tool. The same controls
work with `--image`. Run these after `tools/build-gallery.sh out/gallery`.
Replace `tree` with `png` and redirect stdout to see the result.

```sh
out/gallery tree bitmap left b tap 185 137  # Bilinear tower close-up
out/gallery tree bitmap t down down         # Repeat at 112 × 68
out/gallery tree bitmap m down tap 164 141  # Zoom at a reflected corner
out/gallery tree bitmap n up up b            # Filtered nine-slice, 14 px inset
out/gallery tree bitmap c x y                # Fit a square from the right edge
```

Use `up` and `down` to adjust tile size or the common slice inset.
The inset is limited by the current crop and box. Toggle `t`, `m` or
`n` again to restore the last radio mode. Press `c` for the largest
square crop in Fit. The `x` and `y` keys cycle centre, end and start on
each axis for the square selection and ordinary image placement. Press
`c` again, tap the cropped picture or use `press` to clear the square.
