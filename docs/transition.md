# Transitions

[North Head](../examples/transition.oil) crossfades a coastal view from
sunset to night. Open the station log while the sky is changing and reverse
the log before it settles. The clock follows the sky's progress. Its digits
are painted once per frame to keep them legible.

![Six captured North Head frames showing a crossfade, a sliding log and its reversal](../examples/transition.png)

The [replay script](../examples/transition.json) starts with Right. The
contact sheet reads left to right, first the initial view, then samples
at 300, 450, 600, 720 and 795 ms. At 600 ms Escape starts the exit.
At 720 ms Enter reverses it at half presence. At 795 ms the log occupies
174 of its 232 pixels.

## Controls

- Left and Right select sunset and night. The two buttons do the same.
- Enter or the Station Log button toggles the log. Tap the view to open
  it, then use the close button, Escape or a tap on the exposed view to
  dismiss it. The view selectors remain available with the log open.
- With pointer capture, drag the body of the log to the right and release.
  A pull of 58 pixels or more dismisses it. A shorter pull or cancellation
  returns to open. A drag can begin during entrance.
- Tab or the Reduce Motion switch changes both tracks. The sky takes
  600 ms either way. The log enters in 300 ms and leaves in 240 ms.
  Reduced motion replaces travel with a fade in place of at most 180 ms.

With the `transition` scene registered, sample the gallery at a chosen time.

```sh
out/gallery --scene transition --script examples/transition.json --at 0.795 --snap out/log.png
out/gallery tree transition right at 300 tap 390 310 at 600 escape at 720 press at 795
out/gallery png transition tab press at 90 > out/reduced.png
```

For hosts with pointer scripts, route `down`, `move`, `up` and `cancel` to
`transition_scene_pointer(phase, x, y, allowed)` in local coordinates.
Capture only an accepted down. Error 2 on down leaves the tap to the
host, including on the close button. A denied event returns error 1
without a state change. The [drag replay](../examples/transition_drag.json) releases at 520 ms and
leaves the remaining half of the exit to finish at 640 ms.

```sh
out/gallery --scene transition --script examples/transition_drag.json --at 0.4 --tree -
```

## Using a track

[The module](../src/transition.oil) depends only on
[surface.oil](../src/surface.oil). Reserve `transition_cells()` consecutive
cells per track. `transition_fits(b)` checks the gallery state range
41000 through 48999. Initialize before use and keep each range exclusive.

```oil
transition_init(41000, false, 300, 240);
transition_set(41000, true);
let changed = transition_tick(41000, 150);
let half = transition_value(41000);
transition_set(41000, false);
let finished = transition_tick(41000, 270);
```

- The initial value is settled. Call `transition_tick(b, ms)` with
  absolute milliseconds before dispatching input, including while idle.
  Equal or earlier samples do nothing. Ticks report a changed value or
  completion. The example above reaches 500000 millionths at 150 ms,
  reverses without a jump and lands at zero exactly 120 ms later.
- `transition_target(b)` is the requested logical state.
  `transition_mounted(b)` keeps a single layer available throughout exit.
  `transition_active(b)` reports a running clock. Durations fit u32.
  A zero duration lands synchronously. For a reversal, multiply the new
  full duration by the remaining distance and round up to the next ms.
  Repeating the current target leaves the deadline unchanged.
- `transition_hold(b, p)` suspends the tween for direct manipulation
  and clamps the displayed value to 0 through 1000000. The clock still
  advances. Release with `transition_set`, even for the same target.
- `transition_reduce(b, true)` removes spatial displacement immediately.
  An active leg with more than 180 ms remaining restarts from its current
  opacity at the capped rate. Shorter legs keep their deadline. If the
  setting is turned off during a fade, travel resumes after that track
  next settles.

## Compositing and hits

Use `transition_capture(layer, x, y, w, h)` to save an opaque RGB
rectangle, or fill the tightly packed cells directly. A layer needs
`w * h` cells above the active framebuffer, within the 4194304-cell
workspace. Check `transition_layer(layer, w, h)` at the largest surface
size in use. Keep layers distinct from each other and other live data.
Repaint the destination background before each frame.

```oil
transition_paint(b, first, second, x, y, w, h, travel);
let hit = transition_hit(b, first, x, y, w, h, travel, px, py);
```

The track at zero shows `first`, at one million it shows `second`.
Use `first = 0` for a single layer over live content. Travel ranges
from zero for an in-place crossfade to `w` for a horizontal push. The
first layer moves left and the second enters from the right. Each
uncovered sample comes from the destination. Channels are mixed once
with complementary weights and rounded to nearest, half up. This avoids
darkening the middle of an opaque crossfade.

Painting and picking use the same rounded edge, half-open destination
and surface clip. A hit returns the target's source index
`local_y * w + local_x`. Error 2 means a miss. The outgoing image
immediately loses input. A new target at zero opacity cannot be hit.
`transition_target` identifies which image owns a returned index.
For a third destination, call `transition_replace(b, first, x, y, w, h)`
on the last painted composite before replacing `second`. This snapshots
the rectangle and starts a fresh entrance. The rectangle must be fully
inside the framebuffer. Paint unrelated foreground controls afterwards.

### North Head workspace

| Half-open cell range | Purpose |
|---|---|
| [41000, 41010) | Sky track |
| [41010, 41020) | Log track |
| [41020, 41022) | Captured x and starting presence |
| [500000, 594976) | Sunset, 448 × 212 |
| [600000, 694976) | Night, 448 × 212 |
| [700000, 749184) | Station log, 232 × 212 |

Setup renders each illustration once. These locations stay above the
800 × 512 browser framebuffer ending at 475136 and below the gallery
copy at 800000 and imported image at 1000000. The packed pixel arena
remains available for strips and traces. For a trace, the visible log
has width `transition_log_width()`, right edge 472, top 68 and height 212.

## Rune comparison and limits

The reference is [Rune d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd).

| Reference rule | Crude behavior |
|---|---|
| [Presence and revival](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/scene/phase.rs#L258-L289) preserve the presented pose when a removal reverses. | A single scalar drives both opacity and translation. A change of direction starts at the sampled pose. |
| [Proportional tweens](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/layer.rs#L67-L111) shorten a reversal using the remaining fraction of the previous span. | The two endpoints always span one full unit. Reversals use the [zero-velocity policy](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/curve.rs#L23-L45). The log borrows the [SETTLE timing pair](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/tokens.rs#L18-L19) for timed tweens. |
| [Reduced presence](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/props.rs#L62-L87) caps fades at 180 ms and keeps instant changes instant. | Travel disappears and opacity uses [ease-in-out](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/easing.rs#L30). The caller supplies the preference. |
| [Push and slide](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/transition.rs#L263-L288) have distinct opacity and direction rules. | The pair uses a fading horizontal push. A single log slides back out the same edge with a fade on both legs. Rune's asymmetric slide enters opaque and leaves through the opposite edge. |
| [Pointer tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/tests/pointer_hit.rs#L5-L44) follow current geometry and release exiting nodes. | Picking uses the translated source rectangle and excludes exits, fully transparent targets and clipped pixels. |

These are fixed-point timed tracks with RGB24 snapshots. There is no
spring momentum, automatic keyed subtree retention, per-pixel alpha,
vertical travel, blur or scale. Replacing a pair freezes its old pixels.
The drag threshold is a scene choice. The tests compare Crude frames
across CPU targets and only the easing function directly against Rune.

## Verification

Run `python3 tests/transition.py` with `OIL_HOME` set to the Oil checkout
(default `../oil`). Set `QEMU_AARCH64` on Linux x64 to include ARM64.
The [test runner](../tests/transition.py) builds the real gallery using
a temporary manifest if needed. It checks [Oil logic](../tests/transition.oil),
timed trees, denied actions, midpoints against independently blended
pixels and all six captured frames. Pass `--capture NEW.png` to write
a fresh sheet instead of checking the committed one. Pass `--pointer`
after wiring gallery drag dispatch to compare a held gesture with the
same pose reached by reversing a timed exit.

For the direct easing check, set `RUNE_EASING` to the pinned checkout's
`crates/rune-motion/src/easing.rs` and install `rustc`. The test checks
the source blob ID and compiles that file unchanged. At 10001 uniformly
spaced inputs, the largest measured error was 0.7114 millionths.
