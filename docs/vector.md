# Vector paths

[Paper Fox](../examples/vector.oil) uses the fox silhouette for both drawing
and hit testing. Tap the fox or the Nodes switch, or send `press`, to show
the construction lines and anchors. Tap a swatch or use `left` / `right`
(`back` / `tab`) to cycle colors. The [replay](../tests/vector.replay)
turns on the anchors and selects Jade.

Smooth starts on. Use `a` to compare crisp and antialiased fills, or
`r` to turn the fox clockwise by 90°. Hover to inspect the fill, the
outline (within three pixels) or a round ear handle. With Nodes on,
drag either ear tip to reshape the ear. Escape cancels a drag.
Use `+`, `-` or the wheel over the canvas for centered zoom in 25%
steps from 50% to 150%. Sideways poses fit at 75% of the upright scale.
Zoom can crop the tips. Tap the percentage or use Home to restore the
original geometry, rotation and zoom while keeping the color and switches.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery tree vector right a
out/gallery tree vector press r
out/gallery tree vector move 248 180 move 122 213
out/gallery tree vector press grab 137 81 move 152 92 release 174 104
out/gallery tree vector - wheel 248 176 0 -64
```

Use `png` in place of `tree` and redirect stdout to save the frame.
The tree reports the current hit, transformed bounds, zoom, angle and,
when Nodes is enabled, each tip's screen coordinates and capture state.

## Drawing on a surface

Load [vector.oil](../src/vector.oil) after [surface.oil](../src/surface.oil).
Reserve 3,074 consecutive cells per independent path within 41000–48999.
Keep that storage exclusive to the path until done. Call `vector_path(p)`
with the first cell to initialize or reuse it.

```oil
let p = 41000;
ensure(vector_path(p) && vector_move_to(p, 20, 80) &&
    vector_quad_to(p, 60, 0, 100, 80) &&
    vector_line_to(p, 60, 100) && vector_close(p), "build path");
ensure(vector_fill(p, false, rgb(255, 189, 76)), "fill");
ensure(vector_stroke(p, 1, rgb(248, 244, 228)), "stroke")
```

- Start each contour with `vector_move_to(p, x, y)`. A second move
  replaces an unused move. Append `vector_line_to(p, x, y)`,
  `vector_quad_to(p, cx, cy, x, y)` or
  `vector_cubic_to(p, bx, by, cx, cy, x, y)`. Curves use 32 equal
  parameter steps rounded to whole pixels. `vector_close(p)` adds the
  closing stroke. Move again before adding more segments.
- `vector_fill(p, even_odd, color)` closes all contours for filling.
  Pass `false` for nonzero winding or `true` for even-odd parity.
  `vector_contains(p, x, y, even_odd)` tests the same clipped pixel center.
  Horizontal spans include their left edge and exclude their right edge.
- `vector_fill_aa(p, even_odd, color)` uses the same winding rules on a
  4 × 4 sample grid per pixel and blends RGB by coverage. A partial
  edge can be visible even when the center misses.
- `vector_transform(p, pivot, dest, percent, turns)` maps the path in
  place. Pack each point with `vector_xy(x, y)`. Scale around the pivot
  by 1–10000 percent and turn clockwise by 0–3 quarter turns, moving
  the pivot to `dest`. Offsets round to nearest, ties away from zero.
  If a point leaves path space, no vertex changes. Use
  `vector_map(point, pivot, dest, percent, turns)` for one packed point
  (16777216 on failure). Stroke radii stay in screen pixels.
- `vector_stroke(p, radius, color)` and the standalone
  `vector_line(ax, ay, bx, by, radius, color)` stamp disks along each
  segment, endpoints included. Radius 0 gives a single-pixel line.
  The maximum radius is 8. `vector_stroke_contains(p, x, y, radius)`
  tests those same disks, skipping implicit closing edges on open paths.
- Use unsigned coordinates through 4095 and 24-bit RGB colors.
  Drawing clips to the current surface. `vector_count(p)` returns the
  number of stored points (up to 512) or 513 for an invalid header.
  Builder and drawing commands return `false` on invalid arguments or
  insufficient room, leaving the rejected command unapplied.

This subset follows Rune's [Path builder](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-core/src/shape/path.rs),
[transforms](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-core/src/vector/transform.rs)
and [fill rules](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-core/src/shape.rs).
The [coverage tests](../tests/vector.oil) check Crude's integer rasterization.
Crude blends each fill separately, including shared facet edges. Strokes
remain crisp. Fractional coordinates, adaptive flattening, arbitrary affine
matrices, SVG parsing and configurable stroke joins or caps are outside
this subset.
