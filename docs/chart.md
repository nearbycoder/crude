# Charts

[The solar example](../examples/chart.oil) plots 13 sample hourly readings.
Tap anywhere in a plot band or use Left and Right to select an hour. Home
and End jump to the edges. Escape clears the readout. Press switches
between a line and upright bars, as do the two buttons above the plot.
Selection survives a style change.

## Using the component

[chart.oil](../src/chart.oil) uses the standard drawing modules and
`number_right` from [slider.oil](../src/slider.oil). After creating a surface,
initialize one chart per disjoint block of caller-owned cells.

```oil
let b = 41000;
ensure(chart_init(b, 3, 80, 90, 320, 150, false), "plot bounds");
ensure(chart_add(b, "MON", 40), "reading");
ensure(chart_add(b, "TUE", chart_gap()), "missing reading");
ensure(chart_add(b, "WED", 65), "reading");
chart_paint(b)
```

- `chart_init(base, capacity, x, y, w, h, bars)` starts an empty series.
  Reserve `12 + 16 * capacity` cells in 41000–48999 for 1–128 bands.
  The plot must be at least 192 × 84 pixels and 8 pixels wide per band.
  Leave 68 pixels to its left, 44 above and 22 below. Initialization,
  appending and scale setting return false without mutation on failure.
- Append a 1–14 byte label and a value from 0 to 4,294,967,295. Use
  letters, digits, spaces and `+ - . / :`. The sentinel `chart_gap()`
  (4,294,967,296) leaves a break in the line or an empty bar and reads
  as JSON null. Wider labels are thinned on the axis only.
- The automatic scale starts at zero and rounds up to a multiple of
  1, 2 or 5 times a power of ten. Empty, all-gap and all-zero series use
  0–1. `chart_scale(base, step, ticks)` fixes the ceiling at step × ticks
  for 1–5 intervals and a positive 32-bit step. It rejects ceilings above
  9,999,999,999 or below existing data. `chart_auto(base)` restores fitting.
- Call `chart_key(base, key, allowed)`, `chart_tap(base, x, y, allowed)`,
  `chart_select(base, index, allowed)` or `chart_mode(base, bars, allowed)`.
  Success returns the zero-based selection or `chart_none()` (128).
  Errors 1, 2 and 3 mean denied, miss and unknown key respectively.
- Clear the background before each `chart_paint(base)`. For inspection,
  `chart_tree(base, name)` writes one JSON line including the selected
  readout and every band's accessible name, value and hit bounds. The
  chart name uses the label alphabet and allows up to 80 bytes.

The equal bands, zero baseline, guide and band readout follow Rune's
[line](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/chart/line.rs)
and [bar](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/chart/bar.rs)
charts. Crude supports a single unsigned integer series, upright bars
and persistent selection by key or tap. Pointer hover, multiple series,
horizontal bars and custom value formatters are outside this subset.
