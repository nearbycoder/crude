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

## Trying the five cases

Tap a footer button or use its letter key. Press the active preset
(`s`, `m` or `w`) again to restore the original layout. The panels keep
their weights and focus. The tree reports each panel's resolved basis,
minimum, line, main size and bounds.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree flex s tab left
out/gallery tree flex s right m
out/gallery tree flex w right
out/gallery tree flex w a a a
out/gallery tree flex w press a r tap 110 140
```

| Case | What to check |
|---|---|
| 041 · Shrink | Bases of 40%, 50% and 30% resolve to 179, 224 and 134 px. Lowering B's weight yields widths of 157, 170 and 101 px. |
| 042 · Min B | With A's weight raised, B stops at 48% (215 px). A and C share the remaining deficit and end at 122 and 91 px. |
| 043 · Wrap | A and B grow to 193 and 245 px on the first row. C fills the second row at y = 178. |
| 044 · Align | Each `a` cycles the alignment. Three presses select space-between, placing the rows at y = 90 and 220. |
| 045 · Reverse | `r` flips the cross axis. In centered columns, A and B start at x = 247. The tap selects C at x = 53. |

Both `a` and `r` enable wrapping. Replace `tree` with `png` and redirect
to a file to see a frame.

## API

[The module](../src/flex.oil) needs only `surface.oil`. Give each container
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
  a container. Either axis accepts `flex_start()`, `flex_center()` or
  `flex_end()`. Justification also supports `flex_between()` to distribute
  extra space across gaps. Cross-axis alignment also supports `flex_stretch()`.
- `flex_item(base, basis, min, max, grow, shrink, cross)` appends a child.
  Sizes, gap and weights are integers from 0 through 65535. The basis is
  clamped to the main-axis limits. Shrink uses the clamped basis times
  the factor. A zero factor disables that adjustment.
- Supply `flex_percent(n)` for the basis or minimum with an integer
  from 0 through 100. Each reflow rounds against the full main dimension
  before subtracting gaps, with halves rounding up. The pixel maximum
  caps a percentage minimum.
- `flex_layout(base, x, y, width, height)` reflows from the original bases.
  Origins are unsigned 32-bit pixels. Children at a limit stop sharing
  the adjustment. Cumulative rounding conserves pixels. If fixed sizes,
  minima and gaps prevent a fit, the return value gives the excess pixels
  beyond the end. The caller decides whether to clip. This single-line
  layout caps cross sizes to fit and ignores them for stretch.
- `flex_wrap(base, x, y, width, height, line_gap, content, reverse)` starts
  a new line when adding the next clamped basis and gap would exceed
  the main dimension. Each line resolves weights and justification
  independently. Its largest child cross size sets the natural breadth.
  Use `flex_start()`, `flex_center()`, `flex_end()`, `flex_between()`,
  `flex_stretch()`, `flex_around()` or `flex_evenly()` for content.
  Stretch divides spare pixels across lines. The container's item
  alignment positions children within each line.
- `reverse` mirrors the cross axis including item alignment. Source order,
  hit indices and zero-based `flex_line(base, index)` stay stable.
  `flex_lines(base)` gives the count. The wrap call returns the largest
  main overflow. `flex_cross_overflow(base)` gives excess cross pixels.
  When space runs out, lines keep their sizes and gaps, and the stack
  extends down or right even when reversed.
- `flex_nested(base, parent, index, inset)` reflows a separate line inside
  a resolved parent child with equal padding on all sides. Repeat after
  each parent reflow. Read results with `flex_x`, `flex_y`, `flex_w` and
  `flex_h` using base and zero-based index. `flex_hit(base, x, y)` excludes
  right and bottom edges and returns `flex_count(base)` on a miss.

[Rune uses Taffy](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-taffy/src/lib.rs).
[Tests](../tests/flex.oil) check the seven sets of wrapped row positions
from the [pinned Rune example](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-taffy/src/grid_tests.rs#L625-L660)
alongside local reflow, reversal, hit and paint checks. This subset uses
integer pixels and explicit cross sizes. It omits intrinsic measurement,
baseline alignment, fractional weights and main-axis reversal.
