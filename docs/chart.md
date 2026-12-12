# Charts

[The solar example](../examples/chart.oil) compares hourly output from
two rooftop arrays. Tap a band or use Left, Right, Home and End to pin an
hour. Hover to preview both readings. Leaving the plot restores the pin.
Escape clears both. The underlined array controls the crosshair and the
single-array Bars view. Tap its name or use Up for South and Down for
West. The keycaps below the plot also respond to taps.

Press switches between Line and Bars. Step (`t`) holds each reading
until the next band. Stack (`s`) adds West above South and shows the
total of available readings. The horizontal guide follows the top of
the active segment. A missing reading leaves only the vertical guide.
Toggle both guides with `c`.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree chart tap 143 195 move 323 188
out/gallery tree chart down move 173 200
out/gallery tree chart escape home right down press
out/gallery tree chart down s move 323 190
out/gallery tree chart s t left
```

The first command after building pins 08:00 and previews 14:00. Append
`pointer-leave` to restore 08:00. The next shows a missing West sample
at 09:00. Replace `tree` with `png` and redirect to a file to see the plot.

## Using the component

[chart.oil](../src/chart.oil) uses the standard drawing modules and
`number_right` from [slider.oil](../src/slider.oil). After creating a surface,
initialize one chart per disjoint block of caller-owned cells.

```oil
let b = 41000;
ensure(chart_init(b, 3, 80, 90, 320, 150, false), "plot bounds");
ensure(chart_pair(b, "SOUTH", "WEST"), "series");
ensure(chart_add_pair(b, "MON", 40, 12), "reading");
ensure(chart_add_pair(b, "TUE", chart_gap(), 27), "missing South");
ensure(chart_add_pair(b, "WED", 65, 31), "reading");
chart_paint(b)
```

- `chart_init(base, capacity, x, y, w, h, bars)` starts an empty series.
  Reserve `12 + 16 * capacity` cells in 41000–48999 for 1–128 bands.
  The plot must be at least 192 × 84 pixels and 8 pixels wide per band.
  Leave 68 pixels to its left, 44 above and 22 below. Initialization,
  appending and scale setting return false without mutation on failure.
- For two series reserve `25 + 17 * capacity` cells total. Call
  `chart_pair` before appending, with distinct names of 1–5 bytes.
  `chart_add_pair` appends both values together. The original
  `chart_add(base, label, value)` leaves the second value missing.
- Append a 1–14 byte label and a value from 0 to 4,294,967,295. Use
  letters, digits, spaces and `+ - . / :`. The sentinel `chart_gap()`
  (4,294,967,296) leaves a break in the line or an empty bar and reads
  as JSON null. Wider labels are thinned on the axis only.
- The automatic scale starts at zero and rounds up to a multiple of
  1, 2 or 5 times a power of ten. Stack uses band sums, with three
  3-billion intervals for totals above 8 billion to fit ten digits.
  Other styles share the scale of both arrays. Empty, all-gap and
  all-zero series use 0–1.
  `chart_scale(base, step, ticks)` fixes the ceiling at step × ticks
  for 1–5 intervals and a positive 32-bit step. It rejects ceilings above
  9,999,999,999 or below existing data. `chart_auto(base)` restores fitting.
- Call `chart_key(base, key, allowed)`, `chart_tap(base, x, y, allowed)`,
  `chart_select(base, index, allowed)` or `chart_mode(base, bars, allowed)`.
  `chart_series(base, index, allowed)` selects series 0 or 1 in a pair.
  `chart_set_style(base, style, allowed)` accepts 0 Line, 1 Bars, 2 Step
  or 3 Stack. Stack requires paired data and rejects a fixed scale below
  the largest sum. Success returns the pinned index or `chart_none()`
  (128). Errors 1, 2 and 3 mean denied, miss or invalid choice, and
  unknown key respectively.
- `chart_hover(base, x, y, inside, allowed)` reports a change of hover
  band. `chart_cursor(base)` resolves hover first, then the pin.
  Horizontal navigation starts from the pin and dismisses the preview.
- Clear the background before each `chart_paint(base)`. For inspection,
  `chart_tree(base, name)` writes one JSON line including the selected
  and hovered indices, crosshair coordinates and each band's accessible
  name and bounds. The tooltip and bands report the active `value`,
  paired `values` in legend order and stacked `total` (null if both are
  missing). The chart name uses the label alphabet and allows up to 80 bytes.

The equal bands, zero baseline, guide and band readout follow Rune's
[line](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/chart/line.rs)
and [bar](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/chart/bar.rs)
charts. Crude limits inputs to one or two unsigned integer series and
upright bars. Horizontal bars and custom formatters remain outside this
subset. Step, stacking and keyboard pins are Crude extensions.
