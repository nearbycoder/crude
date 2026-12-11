# Flex layout

[The example](../examples/flex.oil) gives three panels a 100 px basis each.
In a row, their weights divide 128 extra pixels. Switching to a column
removes 116 pixels, so a higher weight now makes a panel smaller.
Each panel contains a second line on the opposite axis.

Use `tab` and `back` to move focus. Use `right` or `up` to increase the
weight and `left` or `down` to decrease it. Tap a panel to focus it.
Tap it again to cycle its weight from 1 through 4. Tap Row or Column
or use `press` (Space) to switch axes. The [replay](../tests/flex.replay)
produces heights of 77, 53 and 54 px.

## API

[The module](../src/flex.oil) needs only `surface.oil`. Give each line
a separate block of `flex_cells(capacity)` cells within 41000–48999.
Use `flex_valid(base, capacity)` to check the range for 1–256 slots.
Invalid construction or access fails a precondition.

```oil
flex_row(42000, 2, 8, flex_start(), flex_stretch());
flex_item(42000, 60, 40, 160, 1, 1, 0);
flex_item(42000, 60, 40, 160, 2, 1, 0);
let overflow = flex_layout(42000, 10, 20, 188, 48);
```

The children are 80 and 100 px wide. Both stretch to 48 px tall.

- `flex_row(base, capacity, gap, justify, align)` and `flex_column` reset
  a line. Either axis accepts `flex_start()`, `flex_center()` or
  `flex_end()`. Justification also supports `flex_between()` to distribute
  extra space across gaps. Cross-axis alignment also supports `flex_stretch()`.
- `flex_item(base, basis, min, max, grow, shrink, cross)` appends a child.
  Sizes, gap and weights are integers from 0 through 65535. The basis is
  clamped to the main-axis limits. Shrink uses the clamped basis times
  the factor. A zero factor disables that adjustment. The cross size
  is capped to fit and ignored for stretch.
- `flex_layout(base, x, y, width, height)` reflows from the original bases.
  Origins are unsigned 32-bit pixels. Children at a limit stop sharing
  the adjustment. Cumulative rounding conserves pixels. If fixed sizes,
  minima and gaps prevent a fit, the return value gives the excess pixels
  beyond the end. The caller decides whether to clip.
- `flex_nested(base, parent, index, inset)` reflows a separate line inside
  a resolved parent child with equal padding on all sides. Repeat after
  each parent reflow. Read results with `flex_x`, `flex_y`, `flex_w` and
  `flex_h` using base and zero-based index. `flex_hit(base, x, y)` excludes
  right and bottom edges and returns `flex_count(base)` on a miss.

[Rune uses Taffy](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-taffy/src/lib.rs).
This subset lays out explicit sizes on a single line. It omits wrapping,
intrinsic measurement, percentages, baseline alignment and fractional
weights. [Tests](../tests/flex.oil) check local geometry across widths,
nested alignment, input and paint.
