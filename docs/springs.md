# Loop Queue

Rotate four records with Left and Right. Tab or Shift+Tab moves focus.
Space or Enter activates the focused control. Tap **Hide Dusk** and then
**Add Dusk** while the record is still fading to reverse its exit. The
coloured lines above the queue mark the new destinations. **Reduce** lands
the moving records and uses short fades for subsequent presence changes.
The queue makes no sound.

```sh
out/gallery tree springs right at 80 tap 215 291 at 155 press at 225
out/gallery png springs tab press at 100 > exit.png
out/gallery png springs tap 420 291 tap 215 291 at 90 > reduced.png
```

The [example](../examples/springs.oil) paints exiting records behind
the live list and excludes them from the accessible order immediately.
The tree gives each live record a key, phase, opacity in millionths and
current pixel bounds. The gallery replay rotates the queue, hides a
moving record and brings the same key back during its exit.

## Keyed model

[The module](../src/springs.oil) only requires Crude's surface helpers.
Reserve `springs_slots(capacity)` contiguous cells in 41000–48999, including
room for overlapping exits. Capacity is 1–80. Invalid capacities return
zero. A fresh scene starts at time zero with no keys.

```oil
let b = 41000;
springs_init(b, 4);
let first = springs_put(b, 42, 0, 20, 40, 80, 50, false, true);
let second = springs_put(b, 19, 1, 110, 40, 80, 50, true, true);
let dirty = springs_tick(b, 80);
let hide = springs_remove(b, 42, true);
let move = springs_put(b, 19, 0, 20, 40, 80, 50, true, true);
let next = springs_tick(b, 155);
let revive = springs_put(b, 42, 1, 110, 40, 80, 50, true, true);
```

- `springs_put(b, key, index, x, y, w, h, animated, allowed)` inserts,
  reorders or revives a numeric key at a zero-based final index. Supply
  integer target bounds with right and bottom at most 4096. The caller
  chooses each item's new rectangle. Update the affected siblings in the
  same tick. An animated new key starts transparent at its specified frame.
  An existing key keeps its exact sampled position and velocity for each
  moving edge. Unchanged targets keep running. Pass false for `animated`
  for initial placement or to land a key immediately.
- `springs_remove(b, key, allowed)` takes the key out of layout. A second
  removal during exit has no effect. An entrance below 0.001 opacity
  unmounts immediately. Otherwise the exit retains its slot until a sample
  below 1/255 opacity. Reinsert the key before then to reverse its fade.
- `springs_tick(b, ms)` advances to absolute integer milliseconds. Call
  before edits. It returns true when it sampled motion, including the
  last frame. Idle ticks advance the clock. Old and repeated times do
  nothing. `springs_now(b)` reads the clock.
- `springs_tune(b, enter, exit, layout, allowed)` sets natural periods in
  milliseconds for future motion. Each accepts 100–2000 or zero for instant.
  Defaults are Rune's SETTLE pair (300/240) and REFLOW (400).
- `springs_reduce(b, on, allowed)` switches future layout changes to
  instant and future animated presence changes to a 180 ms ease-in-out
  fade. Instant changes stay instant. Up to eight overlapping fade layers
  add their target deltas. The ninth merges at the combined position and
  velocity. The setting alone leaves existing trajectories intact.
  `springs_land_layout(b, allowed)` ends all travel without finishing fades.
- Match edit results. Success returns the final index for put and zero
  for other model edits. Errors 1–4 indicate denial, unknown key, invalid
  index or bounds or period, and exhausted slots. Errors leave state intact.
  Invalid storage or direct out-of-range slot access faults.

Use `springs_at(b, i)` over `springs_count(b)` for the live order.
`springs_find(b, key)` returns a slot address or zero on a miss. To paint
exits too, scan `springs_slot(b, i)` over `springs_capacity(b)`. For a slot
`p`, `springs_phase(p)` returns 0 free, 1 entering, 2 present or 3 exiting.
Read the key with `cell(p)`. Exit and revival increment
`springs_generation(p)`. Slots can be reused after retirement.

`springs_pixel(p, i)` rounds left, top, right and bottom (indices 0–3) to
nonnegative pixels. `springs_alpha(p)` is clamped to 0–1,000,000,000.
`springs_value(p, i)` and `springs_velocity(p, i)` also accept index 4
for presence. These raw signed quantities use billionths relative to
`springs_zero()`, with velocity per second. Compare to the bias for sign
and use `distance` for magnitude.

## Reference and checks

This implements a flat subset of Rune Motion at
[d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion).
The critical branch of `src/layer.rs` uses
`x = goal + (a + bt) exp(-ωt)`, where `a = x0 - goal`, `b = v0 + ωa`
and `ω = 2π / period`. Oil evaluates the exponential with fixed-point
range reduction and squaring. The solver checks the remaining extrema
against Rune's default scale-2 spatial threshold of 1/256 px or presence
threshold of 0.00001, and ten times that threshold for velocity. It caps
a segment at five periods, position at ±100,000 and speed at ±1,000,000.
The reduced cubic uses control points (0.42, 0) and (0.58, 1). Its endpoint
appears at 180 ms and entry settles on the next millisecond, matching the
reference's slightly longer floating-point duration.

The [Oil tests](../tests/springs.oil) exercise cases from Rune's
`tests/integration/scene.rs`, `spring.rs` and `reduced_easing.rs`, plus
denied input, storage, render and replay checks. For an optional direct
comparison, point `RUNE` at a clean checkout of the pinned commit. This
uses Python 3 and Rust with edition 2024 support only during testing.

```sh
d=$(mktemp -d)
"$OIL" build src/{surface,text,png,ui,widgets,list,slider,springs}.oil \
  examples/springs.oil tests/springs.oil -o "$d/test"
"$d/test"
python3 tests/springs.py "$RUNE" "$d/test"
```

[The comparison](../tests/springs.py) builds Rune Motion directly in a
temporary directory. It checks one frame edge and one presence track
every millisecond through two interruptions and final removal, with and
without reduced motion. Across 2,802 samples on Linux x64, phases matched
and maximum absolute differences were below 0.000036 px, 0.00021 px/s,
0.00000023 opacity and 0.0000043 opacity/s. This measures those trajectories
only. The model covers critical springs, opacity and local rectangle edges.
It omits bounce, nested scenes, delayed effects, matched geometry and
screen-space travel. Rendering uses Crude's integer pixels and RGB blending.
