# Gradients

[Afterglow](../examples/gradient.oil) uses a hard stop for the horizon,
a radial glow, a rounded solar disk and translucent reflections. Use
`left` and `right` to cycle palettes. Use `up` and `down` to adjust sunlight
by ten, or `home` and `end` for zero and full light. Tap a palette or the
sunlight track to set it directly. The [replay](../tests/gradient.replay)
selects Tide and reduces sunlight to 60.

## Editing the sky

Tap **Edit stops** or press `e` to see the ramp without the landscape.
Use **Done** or `e` to return. Each palette keeps its own edits until scene
reset. The sun and reflections still follow the sunlight control.

| Control | Effect |
| --- | --- |
| `a`, `c`, `d` | Add a sampled stop halfway across the widest gap, cycle the selected color through six swatches, or remove it. The editor keeps 2–16 opaque stops. |
| Drag a handle | Move in 1% steps, even across other stops. Escape during capture restores the ramp and selection. |
| `tab` or `down`, `up` | Select the next or previous stop, including overlapping handles. The two horizon colors start at 62%. |
| `left`, `right`, `home`, `end` | Move one step or jump to an endpoint. |
| `i` | Switch between encoded sRGB and linear light. |
| `r` | Reverse the colors and mirror their positions. The selection follows its color. |
| `v` | Cycle vertical, horizontal, diagonal, radial and diamond fills. |

Try these after [building the gallery](gallery.md). Replace `tree` with
`png` and redirect to a file for the corresponding preview.

```sh
out/gallery tree gradient e a c right
out/gallery tree gradient e grab 156 239 move 332 240 release 374 239
out/gallery tree gradient e c i
out/gallery tree gradient e tab r
out/gallery tree gradient e v v v v
```

## Drawing on a surface

Build [gradient.oil](../src/gradient.oil) after [surface.oil](../src/surface.oil).
Reserve 17 consecutive cells per ramp in 41000 through 48999. The base
must be between 41000 and 48983. Initialize a ramp before using it.

```oil
gradient_reset(41100);
gradient_stop(41100, 0, rgb(53, 31, 96), 255);
gradient_stop(41100, 7000, rgb(240, 93, 93), 220);
gradient_stop(41100, 10000, rgb(255, 211, 98), 255);
gradient_linear(41100, 24, 24, 240, 96, 12, 135)
```

- `gradient_stop(base, position, color, alpha)` uses 0 through 10000 for
  positions and 0 through 255 for opacity. Higher inputs clamp. Stops
  are stably sorted by position and the first 16 survive. At a shared
  position the first color wins, then the last color starts the next
  interval. `gradient_count(base)` reports the retained count.
- `gradient_item(base, i)` reads a zero-based stop as position above 32-bit
  ARGB. `gradient_move(base, i, position)` returns its new index.
  `gradient_recolor(base, i, color, alpha)` and `gradient_remove(base, i)`
  edit that stop. Invalid indices fault. `gradient_reverse(base)` also
  reverses the order of colors that share a position.
- `gradient_over(dst, color, alpha)` and `gradient_sample(base, position, dst)`
  return an RGB value over an opaque background. Interpolation uses
  premultiplied, encoded RGB channels with one final rounding per channel.
  Empty ramps leave the destination unchanged. One stop gives a flat fill.
- `gradient_linear(base, x, y, w, h, corner, degrees)` samples pixel centers.
  Whole CSS degrees run clockwise from up through right (90) and down
  (180). The projection spans the full box even when clipped.
- `gradient_radial(base, x, y, w, h, corner, cx, cy, radius)` measures
  circular distance from the center of local pixel `(cx, cy)`. Beyond
  the radius the outer color continues. Both fills use the same rounded
  corners as `panel`. Dimensions and center coordinates may reach 4096.
  Radius must be 1 through 4096. Invalid geometry or storage faults.
- `gradient_sample_mode(base, position, dst, light)` and
  `gradient_fill_mode(base, x, y, w, h, corner, degrees, cx, cy, radius, diamond, light)`
  use linear light for interpolation and compositing when `light` is true.
  Radius zero selects a linear fill. Otherwise `diamond` switches from
  circular distance to the sum of absolute axis distances.

[Tests](../tests/gradient.oil) exercise behavior drawn from Rune's
[gradient API](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-core/src/gradient.rs)
and [source-over renderer](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-ref/src/lib.rs).
Crude uses fixed-point projection and distances on one opaque RGB surface.
Linear light uses a quantized sRGB table and nearest decoded channel values,
so rounding can differ from Rune's floating-point results. Diamond fills
are a Crude extension. Glyph masks, antialiased edges and other blend modes
are outside this subset.
