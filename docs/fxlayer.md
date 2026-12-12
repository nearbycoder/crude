# Dusk Radio

The [example](../examples/fxlayer.oil) blurs a sunset behind a translucent
radio panel. Use Tab or Shift+Tab to change controls, arrows to adjust,
Home and End for the limits, or tap a track. Blur sets the standard
deviation in pixels. Opacity fades the entire panel, including the lettering.
Saturation adjusts the colors under the glass, with 100 for the original
colors. Shadow adjusts the opacity of the offset shadow. With blur at zero,
the tint remains and saturation has no effect.

The [replay](../tests/fxlayer.replay) ends with blur 8, opacity 90%,
saturation 50%, shadow 75% and focus on opacity.

## Drawing

Build [fxlayer.oil](../src/fxlayer.oil) after the standard gallery sources
through slider. Reserve nine consecutive cells per descriptor in
41000 through 48999. Start with an active RGB surface and paint the
background first.

```oil
let b = 41100;
ensure(fxlayer_init(b, 40, 30, 120, 60, 16), "glass bounds");
fxlayer_clip(b, 0, 0, 200, 100);
let vibrant = fxlayer_then(fxlayer_identity(), "saturate", 140);
let grade = fxlayer_then(vibrant, "contrast", 110);
fxlayer_backdrop(b, 8, grade, 255);
ensure(fxlayer_shadow(b, 40, 38, 0, 16, 0, 120, true), "shadow size");
fxlayer_begin(b);
fxlayer_fill(b, 0, 0, 120, 60, 0, rgb(16, 22, 39), 160);
fxlayer_border(b, 1, rgb(255, 255, 255), 96);
fxlayer_text(b, 25, 23, "ON AIR", 2, rgb(255, 255, 255), 255);
fxlayer_composite(b, 255)
```

- `fxlayer_init(b, x, y, w, h, radius)` returns false for invalid storage,
  origins above 2048 or invalid canvas sizes. The radius clamps to half
  the smaller dimension. `fxlayer_clip(b, x, y, w, h)` replaces the device
  scissor, with right and bottom edges excluded. Both use unsigned pixels.
  Output also clips to the surface. The scissor limits output only.
- `fxlayer_backdrop(b, sigma, grade, opacity)` reads the surface with a
  three-sigma margin, repeats the outermost frame pixels, blurs, adjusts
  color and blends inside the rounded box. Zero sigma skips the whole
  operation. Compose up to four filters left to right with
  `fxlayer_then(grade, name, percent)`. The names are `brightness`,
  `contrast` and `saturate`. Use 0 through 200. Unknown names and 100%
  pass through. Start with `fxlayer_identity()`. Exceeding the stage or
  percentage limit for a known filter faults.
- `fxlayer_shadow(b, left, top, spread, blur, color, alpha, outside_only)`
  uses the absolute origin of the offset copy before nonnegative spread.
  For example, y=38 above gives an 8 px downward offset. Blur clamps to
  32 and equals twice sigma. Set `outside_only` to cut out the original
  rounded box. Zero blur gives a crisp ring for an aligned shadow, a
  solid offset copy otherwise, or sigma 0.5 for an offset with a cutout.
  The function returns false without drawing for origins above 2048 or
  when the padded mask does not fit. Each side adds spread and, for a
  soft shadow, ceil(3 × sigma) + 1 pixels.
- `fxlayer_begin(b)` clears a transparent group. Draw in local coordinates
  with `fxlayer_fill(b, x, y, w, h, radius, color, alpha)`,
  `fxlayer_border(b, thickness, color, alpha)` and
  `fxlayer_text(b, x, y, label, scale, color, alpha)`. Fills allow sides
  through 2048. Text uses Crude's pixel font at scales 1 through 16.
  Call `fxlayer_blur(b, sigma)` to blur the group so far, with transparent
  pixels beyond the canvas. Leave room for the halo inside the group.
  Both blur APIs clamp integer sigma to 16.
- `fxlayer_composite(b, opacity)` applies the rounded mask and opacity
  once to the group. All colors use Crude RGB and all alpha and opacity
  inputs clamp to 255. The renderer uses linear-light premultiplied
  source-over with 1/16384 units. Color adjustments operate on straight
  sRGB bytes with Rec. 709 luminance.

## Storage and scope

Multiple descriptors can coexist. Finish each group before starting another
group, backdrop or shadow. They reuse one canvas. Beginning a group or
painting an effect initializes its scratch before reading it. Calling group
operations without the matching active group faults. Surfaces must have
at most 184464 pixels so they end before cell 250000. A 496 × 368 frame
ends at cell 248063. Tables, a padded line buffer, weights and scratch
metadata occupy 250000 through 269999. The canvas uses 270000 through
499999. `fxlayer_fits(w, h)` accepts 1 through 2048 per side and up to
230000 pixels including padding. There are no dynamic pixel allocations.

This subset follows Rune's [effect composition](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/fx.rs)
and [backdrop ordering](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/backdrop.rs).
It uses full-resolution separable Gaussian passes for both blur paths.
Rune uses a dual-filter pyramid for backdrops and can downsample wide
layer blurs. The results can differ, especially around high-contrast
edges. Nested layers, arbitrary shader registration, per-corner radii,
inset shadows, negative spread and general color matrices are outside
this implementation.

## Checks

The [Oil tests](../tests/fxlayer.oil) include Rune's
[stripe fixture](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/tests/integration/backdrop_blur.rs).
At (100,60) the blurred stripes yielded RGB (188,188,188) and a red
tint at alpha 128 yielded (225,137,137).

Run the optional [numerical comparison](../tests/fxlayer_reference.py)
from the repository root with `OIL` set to the native compiler, Python 3,
rustc and a trusted Rune checkout at d14c95174d9eaa414724c7c3fc16035a522790fd.

```sh
python3 tests/fxlayer_reference.py /path/to/rune
```

The script compiles the Rust kernel and CPU shadow functions in a
temporary directory. Maximum absolute differences were 0.00001500
across 832 normalized kernel coefficients (sigma 0.5 through 16 in
half steps) and 0.00005197 across 616 shadow alpha samples near one
corner of an 80 × 32 box with radius 12 and sigma 2. Against Rune's
separate 4× sampling grid the maximum differences were 0.031815 for
Oil and 0.031832 for Rune CPU. These checks cover the sampled functions
and fixture only.
