# Path Studio

Three overlapping ellipses show how fill rules treat a point covered twice.
The coral line puts two sharp joins between curved ends. Use Tab or Shift+Tab
to pick a control. Left and Right cycle its value. Press, Enter or a tap
advances it. The [replay](../tests/pathdraw.replay) switches to nonzero fill,
round joins and square caps.

```sh
out/gallery tree pathdraw right tab right tap 400 290
out/gallery png pathdraw tab left tab left > bevel.png
```

## Drawing a path

[The renderer](../src/pathdraw.oil) needs only Crude's surface module.
Reserve 225 cells for the path and 7,696 separate cells for paint scratch,
both within 41000..48999. The base addresses below work in a fresh scene.
Painting reuses scratch and preserves the path. No heap-backed image,
per-frame strings or external libraries are needed.

```oil
let p = 41000;
let s = 41225;
ensure(pathdraw_init(p) &&
    pathdraw_move_to(p, pathdraw_xy(12, 60)) &&
    pathdraw_quad_to(p, pathdraw_xy(40, 0), pathdraw_xy(68, 60)) &&
    pathdraw_line_to(p, pathdraw_xy(110, 12)), "build path");
ensure(pathdraw_fill(p, s, false, rgb(86, 230, 190), 160) &&
    pathdraw_stroke(p, s, 1536, 1, 0, 1024, rgb(248, 244, 228), 255), "paint path")
```

- `pathdraw_xy(x, y)` packs nonnegative integer pixels. For signed coordinates
  or fractions use `pathdraw_point(x, y)` with 256 ticks per pixel.
  `pathdraw_neg(384)` represents −1.5. Both constructors return the invalid
  point 0 outside ±4096 pixels. All path commands take packed points.
- `pathdraw_init(p)` starts or clears a path. Append with
  `pathdraw_move_to(p, v)`, `pathdraw_line_to(p, v)`,
  `pathdraw_quad_to(p, control, v)` or `pathdraw_cubic_to(p, c1, c2, v)`.
  A move replaces a trailing lone open move. Lines and curves without
  a move start at the origin, or at the last stored vertex after
  `pathdraw_close(p)`. Closing is idempotent.
- `pathdraw_count(p)` counts flattened vertices including moves, up to 224.
  An invalid header returns 225. Curve subdivision follows Rune's
  `ceil(sqrt(2.5 × control polygon length))`, clamped to 1..256.
  Edge lengths are truncated to 1/65536 pixel and samples rounded to
  1/256 pixel. A command that would exceed capacity returns false in full.
- `pathdraw_transform(p, a, b, c, d, tx, ty)` maps existing vertices in
  place to `(a*x + b*y + tx, c*x + d*y + ty)`, in the order used by
  [rune-paint](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-paint/src/bounds.rs).
  All six entries use signed ticks. Identity is `256, 0, 0, 256, 0, 0`.
  Coefficient magnitudes may reach 64 and translations 4096 pixels.
  Out-of-bounds results fail before any vertex changes. Stroke widths
  are applied in device pixels after transformation.
- `pathdraw_fill(p, s, even_odd, color, alpha)` closes open contours for
  filling. False selects nonzero winding. `pathdraw_contains(p, v, even_odd)`
  tests a geometric point with the same rules, independent of the surface.
  It counts crossings strictly to the right, including the low y endpoint
  and excluding the high one.
- `pathdraw_stroke(p, s, thickness, cap, join, limit, color, alpha)` uses
  full width in ticks from 1 to 32768 (128 pixels), rounding the radius
  up to a whole tick. Cap values 0, 1, 2 mean butt, round, square. Join
  values 0, 1, 2 mean miter, round, bevel. Use a miter ratio of 256..4096
  ticks (1..16). Rune's default style is `1, 1, 1024`. Longer miters
  become bevels. Only open ends get caps. A repeated point alone gives
  an empty, circular or square mark according to cap.
- Both paint calls take RGB24 plus alpha 0..255 and clip to the current
  surface. Invalid parameters or overlapping storage return false before
  painting. Each fill and each individual stroked subpath blends once,
  including overlaps. Separate stroked subpaths layer in path order.

## Reference checks and limits

The [Oil tests](../tests/pathdraw.oil) adapt join, cap, degenerate segment
and miter-limit cases from
[Rune's stroke tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-core/src/shape/stroke_tests.rs).
They also check winding, clipping, hit tests, curves, transforms, capacity,
denied input and the [scene](../examples/pathdraw.oil) before and after replay.

For a separate comparison at Rune revision `d14c951`, I passed
`rune_core::shape::expand_stroke` or `triangulate_compound` output to
`rune_ref::Frame::render` as kind 6 triangles with their edge masks.
Each frame was 40 × 40, opaque white on black. The line ran from (10,20)
to (30,20) at width 6. The butt-capped elbow went from (0,10) through
(20,10) to (20,30) at width 8. The same-winding squares spanned
4.5..35.5 and 12..28 on both axes.

| Fixture | Pixels differing out of 1,600 | Largest RGB channel difference |
|---|---:|---:|
| Butt or square cap, each | 0 | 0 |
| Round cap | 20 | 47 |
| Miter at limit 4, bevel, or miter at limit 1.4, each | 0 | 0 |
| Round join | 7 | 14 |
| Nonzero squares | 2 | 51 |
| Even-odd squares | 4 | 51 |

Rune's [CPU shader](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-ref/src/shader/sdf.rs)
uses edge-distance ramps on triangles. Oil integrates horizontal spans at
eight heights per pixel, increasing to 32 or 256 for subpixel strokes.
Very narrow filled features can fall between samples. A 16-bit linear-light
table approximates sRGB blending. Round joins and caps use disks, which can
extend past nearby butt ends on very short segments. Curves flatten before
scaling. Dense crossings increase the cost of sorting each sample row.
The API covers solid paints and solid strokes. SVG parsing, elliptical arc
commands, dashes, gradient paints and layer transforms are outside this module.
