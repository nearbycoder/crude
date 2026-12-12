# Progress indicators

[Library sync](../examples/progress.oil) simulates a countable upload and
a scan with an unknown total. Left and Down subtract five files. Right
and Up add five. Home and End jump to zero and 100. Press or tap the
Motion switch to toggle reduced motion. The example starts 400 ms into
the animation so the moving bar is visible. Try `at 550` to advance it.

Build with `tools/build-gallery.sh out/gallery`. Use `png` in place of
`tree` and redirect to a file to see the same frame.

```sh
out/gallery tree progress end at 200 home at 400
out/gallery tree progress s tap 80 335 right at 400
out/gallery tree progress right right right at 400
out/gallery tree progress press end e at 500
out/gallery tree progress i at 300
```

The first command reverses a 400 ms upload transition halfway through.
The ring and bar now show 40.5% (`fillBasisPoints` 4050). The file count,
percentage and accessible range already report the new target of zero.
The remaining commands exercise these controls and milestones.

- **S** cycles through a continuous bar, ten segments and twenty segments.
  Each segment fills proportionally, including the current partial batch.
- The stage badge and accent follow the count. The first quarter starts
  after zero, the middle at 25 files, the final quarter at 75 and completion
  at 100. Three Right presses from 62 reach the final quarter.
- With Motion off, the upload snaps to its target and the index bar holds
  still. **E** marks just the index icon as essential so it keeps turning.
- **I** cycles through the dot radar, third-circle loader and quarter-circle
  sweep. The index always has an unknown total. Tap the corresponding
  footer button for any of the three letter shortcuts.

[The module](../src/progress.oil) keeps no state. Repaint the background
before drawing a frame. Use top-left pixel coordinates, RGB colors and
absolute elapsed milliseconds. Set `total` to 1 through 4,294,967,295
for a determinate indicator. Values above the total clamp to completion.
A zero total selects indeterminate mode for the linear bar, circle and node.

- `progress_transition(start, target, elapsed, duration, reduced)` samples a
  smoothstep curve. Endpoints clamp to 0–10000. Use milliseconds with a
  32-bit duration, zero for an instant change. Pass the current sample
  as the next start to retarget without a jump.
- `progress_reached(value, total, percent)` tests an inclusive 0–100 threshold
  before rounding. An unknown total never reaches a threshold.
- `progress_segments(x, y, w, h, value, total, count, gap, ink, track)`
  requires a known total and at least one pixel per segment after gaps.
  It leaves gaps untouched and distributes spare pixels across the bar.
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
- `progress_loader(x, y, size, ms, reduced, ink, background)` draws a
  third-turn arc on a 20% tint, rotating every 900 ms at 30 fps. It holds
  at noon. Pass `progress_held(reduced, essential)` as the motion flag
  to opt an individual indicator into essential motion.
- `progress_node(name, description, x, y, w, h, value, total)` emits a
  JSON `progressbar` child. Use a nonempty name and printable ASCII.
  Known totals include `[fraction,0,1,null]` rounded to four decimals
  and a whole percentage. A nonempty description overrides the percentage.
  Unknown totals omit the range and only report a supplied description.
  The example exposes one node per task to avoid duplicate announcements.

The [tests](../tests/progress.oil) cover clipping, endpoints, timing,
reduced motion, input denial and the difference between 61% and 62%.
Upload easing, segments and milestone badges are Crude extensions.
The integer rasterizer approximates arc geometry and dot fading.
Rune's [feedback controls](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/feedback.rs)
also offer theme metrics, configurable pacing and renderer-managed timers.
See the reference [circle](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/progress_circle.rs)
and [spinner](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/spinner_rate.rs)
tests for those behaviors.
