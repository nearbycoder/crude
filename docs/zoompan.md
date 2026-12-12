# Soundings

Explore an island chart in a 448 × 220 viewport. The amber frame on
the overview shows which part of the 896 × 400 chart is visible. The
[example](../examples/zoompan.oil) samples terrain in source coordinates
and keeps the waypoints and their labels at a readable screen size.

```sh
out/gallery tree zoompan tap 103 176 + left
out/gallery png zoompan 1 grab 160 140 release 240 170 > out/islands.png
out/gallery tree zoompan 1 grab 160 140 move 600 440 escape
```

- Tap a point on the chart to zoom in there. Use `+` or `=` to zoom in
  around the center and `-` or `_` to zoom out. Each step is a factor
  of √2. The chart starts at 50% and allows 25% through 800%.
- Drag to move the chart. Escape cancels a drag. The arrows move the
  viewing window by 32 pixels in the indicated direction.
- `0` or Home fits the chart. `f` fills the viewport, cropping the sides.
  `1` centers the chart at natural size. The five buttons below the
  chart provide the presets and both zoom steps.
- The tree reports the scale, center-relative pan and visible source
  rectangle in pixels as `[x,y,width,height]`. At natural size the
  centered crop is `[224,90,448,220]`. The drag in the second command
  moves the chart right 80 and down 30, yielding `[144,60,448,220]`.

## Model

[zoompan.oil](../src/zoompan.oil) needs only
[surface.oil](../src/surface.oil). Reserve `zoompan_cells()` consecutive
cells (18) within 41000..48999 for each model. The example uses 41000
through 41017 and keeps its paint scratch in 41100 through 41547.

```oil
let b = 41000;
zoompan_init(b, 800, 600, 400, 300, false);
let changed = zoompan_zoom_at(b, 1000000, zoompan_pos(200), zoompan_pos(150));
let moved = zoompan_pan_by(b, zoompan_pos(80), zoompan_neg(30));
let left = zoompan_source(b, 0, false);
let span = zoompan_visible_size(b, 0);
```

Dimensions, padding, and pointer samples are whole pixels. Scales,
factors, source edges and lengths are unsigned millionths. Signed values
use the Oil fixed encoding of 10¹² plus the signed number of millionths.
Use `zoompan_pos(n)`, `zoompan_neg(n)` and `zoompan_zero()` for whole
positive, negative and zero coordinates. The snippet puts the left edge
at 120000000 and the visible width at 400000000.

- `zoompan_init(b,w,h,vw,vh,unbounded)` starts bounded content in Fit.
  The unbounded option starts at 1× with zero pan and allows movement
  beyond content edges. `zoompan_measure(b,w,h,vw,vh,padding)` updates
  geometry. Fit recomputes the scale at each resize. Held views keep
  their raw placement even when a larger pane temporarily limits pan.
- `zoompan_limits(b,lo,hi,grows)` defaults to 250000, 8000000 and false.
  Fit caps at natural size unless growth is enabled. Limits apply last.
  The room on each axis is at least one pixel after subtracting both
  pads. Bounded pan centers axes that fit and limits the others to half
  their excess. `zoompan_overflows(b)` uses Rune's half-point tolerance.
- `zoompan_fit(b)` resets to automatic fit. `zoompan_fill(b)` is a
  centered Held preset. `zoompan_fit_rect(b,x,y,w,h)` holds a fitted
  world rectangle with a signed top left and whole dimensions.
  `zoompan_view(b,scale,x,y)` sets raw scale and signed pan directly.
  Scale zero selects Fit.
- `zoompan_zoom_at` takes an absolute scale and signed viewport-local
  coordinates. It keeps the world point fixed until pan bounds intervene.
  `zoompan_zoom_by(b,factor)` zooms about the center. `zoompan_pan_by`
  takes signed screen deltas. These calls return whether the resolved
  view changed. A clamped no-op preserves Fit.
- Use axis 0 for x and 1 for y. `zoompan_scale(b)`, `zoompan_pan(b,axis)`,
  `zoompan_origin(b,axis)` and `zoompan_content_size(b,axis)` describe
  the resolved placement. Origin includes pan. `zoompan_screen_to_world`
  and `zoompan_world_to_screen` take `(b,axis,point)` and return a signed
  point. `zoompan_source(b,axis,end)` returns the near or far edge of
  the viewport clipped to finite content, including the padding area.
  `zoompan_visible_size(b,axis)` returns the difference.

## Input and limits

Use `zoompan_key(b,key,allowed)` for the zoom keys and `0`, bare or with
`ctrl+` or `cmd+`. Alt chords are unhandled. Send pointer samples to
`zoompan_pointer(b,phase,left,top,x,y,clicks,allowed)` with the viewport
origin and the pointer in the same coordinate system. Capture a successful
`down` and route `move`, `up` and `cancel` even outside the viewport.
Error 1 denies input without mutation, 2 misses on down and 3 rejects
invalid input or gesture order.

`zoompan_captured` starts on press. `zoompan_panning` starts at three
pixels of radial travel. The first pan includes all travel. Later
samples apply incremental deltas, including the final release location.
Cancel restores the original raw view. An up with two clicks and no drag
fits. The gallery passes no click count, so its scene adapter uses a
stationary single release for focal zoom. Arrow panning, tap zoom and
Fill are example extensions.

Hosts with wheel and pinch events can call
`zoompan_wheel(b,dx,dy,x,y,command,alt,touch)` and
`zoompan_magnify(b,delta,x,y)` after checking permission. All numeric
event arguments use signed coordinates or signed fractional deltas.
Command means Ctrl or Cmd. Command-wheel without Alt zooms at the
pointer. Plain wheel pans and returns false at a blocked edge unless
the gesture is touch. The gallery window sends native wheel events. Use
`out/gallery tree zoompan 1 ctrl+wheel 168 133 0 32` or
`out/gallery tree zoompan 1 magnify 168 133 0.25` for headless replay.
X11 has no native pinch or GPU live-offset binding.

Content must be 1..16384 pixels per axis, viewport and padding 0..16384.
Scale limits range from 0.001× to 32× with the upper bound raised to at
least the lower. Rectangle extents and unsigned pointer samples go up
to 1000000. Signed coordinates saturate at ±1000000, free pan at
±500000. Integer inputs have no NaN. Fit rounds down and Fill rounds up
to millionths before clamping.

[Model tests](../tests/zoompan.oil) use fixtures from Rune's
[headless controller](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/zoom_pan_tests.rs)
and [canvas tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/zoom_pan/tests.rs).
For an optional numerical comparison, set `OIL` to the host compiler and
run the following from the repository root with Rust and Python 3.

```sh
python3 tests/zoompan_compare.py /path/to/rune
```

The check compiles the checkout's geometry module in a temporary
directory. Across its 1000 cases at d14c951, observed maximum absolute
differences were 0.000001079 in scale, 0.0232965 screen points in pan
or origin and 0.002911938 world points in inverse mapping. These are
sample results. Rune uses f32 and repeated transforms can accumulate
different rounding errors.
