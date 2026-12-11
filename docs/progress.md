# Progress indicators

[Library sync](../examples/progress.oil) simulates a countable upload and
a scan with an unknown total. Left and Down subtract five files. Right
and Up add five. Home and End jump to zero and 100. Press or tap the
Motion switch to toggle reduced motion. The example starts 400 ms into
the animation so the moving bar is visible. Try `at 550` to advance it.

[The module](../src/progress.oil) keeps no state. Repaint the background
before drawing a frame. Use top-left pixel coordinates, RGB colors and
absolute elapsed milliseconds. Set `total` to 1 through 4,294,967,295
for a determinate indicator. Values above the total clamp to completion.
A zero total ignores the value and selects indeterminate mode.

- `progress_linear(x, y, w, h, value, total, ms, reduced, ink, track)`
  draws a pill up to 2048 × 2016. The moving segment spans a quarter of
  the track and crosses it every 1400 ms. Reduced motion centers it.
- `progress_circle(x, y, size, thickness, value, total, ms, reduced, ink, track)`
  fills clockwise from noon with round caps. The outer radius is 7/16
  of the size. Thickness clamps to that radius. Zero draws nothing.
  Unknown totals use a rotating quarter circle, an extension to Rune.
- `progress_spinner(x, y, size, ms, reduced, ink, background)` draws two
  clockwise trails in a 5 × 5 grid of dots on a solid background.
  Both sweeps and the quarter circle share a 1800 ms cycle at 30 fps
  and hold the 20% pose under reduced motion. Square sizes cap at 2048.
- `progress_node(name, description, x, y, w, h, value, total)` emits a
  JSON `progressbar` child. Use a nonempty name and printable ASCII.
  Known totals include `[fraction,0,1,null]` rounded to four decimals
  and a whole percentage. A nonempty description overrides the percentage.
  Unknown totals omit the range and only report a supplied description.
  The example exposes one node per task to avoid duplicate announcements.

The [tests](../tests/progress.oil) cover clipping, endpoints, timing,
reduced motion, input denial and the difference between 61% and 62%.
The integer rasterizer approximates arc geometry and dot fading.
Rune's [feedback controls](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/feedback.rs)
also offer theme metrics, configurable pacing and renderer-managed timers.
See the reference [circle](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/progress_circle.rs)
and [spinner](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/spinner_rate.rs)
tests for those behaviors.
