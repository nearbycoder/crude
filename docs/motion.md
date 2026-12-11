# Motion

[Alpine Line](../examples/motion.oil) runs a four-second clip in both
directions. The car waits 400 ms at each station. Sample at 2000 ms to see
it halfway across the valley. The [replay](../tests/motion.replay) selects
linear easing and pauses at 1675 ms.

- Press `press` to pause or resume. The return leg keeps its direction.
- Use `left` and `right` to seek by 250 ms, or `home` and `end` to jump to
  a station. Seeking pauses playback.
- Use `up` and `down` to cycle easing curves at the current clip time.
- Use `tab` to reduce motion. The loop stops at its starting pose and
  `press` jumps between stations. Seeking still works. Switching reduction
  off leaves the clip paused.

Tap the time rail to seek or any button to perform its labeled action.

## Sampling a clip

[The module](../src/motion.oil) uses only the helpers in
[surface.oil](../src/surface.oil). Samples use absolute milliseconds
and no mutable state. Reuse one local time for several tracks.

```oil
let t = motion_time(ms, 0, 4000, 0, true, false, reduced);
let x = motion_tween(t, 400, 3200, 92, 404, "ease-in-out");
let light = motion_tween(t, 2500, 800, 255, 90, "linear");
```

- `motion_time(ms, delay, duration, plays, alternate, reversed, reduced)`
  delays the first traversal. Zero plays loops forever. Otherwise the count
  includes the first traversal. Reversed starts at the end. Alternate flips
  direction each leg. Internal boundaries start the next leg and finite
  clips hold the final endpoint. Reduced motion holds a finite clip at that
  endpoint and an infinite loop at its starting pose. Zero duration yields 0.
- `motion_pending(ms, delay, duration, plays, reduced)` includes the initial
  wait. Finished, reduced and zero-duration clips return false.
- `motion_tween(t, delay, duration, first, last, curve)` holds the first value
  before the track delay. It holds the last value at completion, immediately
  at the delay for zero duration. Duration and both endpoints must fit u32.
  Half-unit ties round toward the destination.
- `motion_valid_curve` accepts `linear`, `ease`, `ease-in`, `ease-out` and
  `ease-in-out`. Both `motion_ease(progress, curve)` and
  `motion_cubic(progress, x1, y1, x2, y2)` map millionths to millionths.
  Cubic control coordinates are integer hundredths in 0 through 100.
  Invalid curves, controls or tween ranges fail via `ensure`.

The CSS presets follow Rune's [easing curves](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/easing.rs).
Looping, reversal and explicit seeking draw on Rune's
[playback cursor](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-motion/src/playback.rs).
Crude uses fixed-point interpolation, an explicit reduced-motion flag
and a single policy for finite endpoints. It omits overshoot, velocity
blending, automatic OS preferences and property-specific fades.
[Tests](../tests/motion.oil) cover timing, curve samples, input and pixels.
