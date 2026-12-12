# Calendar

The [example](../examples/calendar.oil) opens on Thursday, February 29, 2024.
The [replay](../tests/calendar.replay) taps March 1 in the trailing days and
moves focus to March 8. The card keeps showing March 1 until another selection.

| Input | Action |
|---|---|
| `left`, `right`, `up`, `down` | Move focus by one day or one week |
| `home`, `end` | Focus the first or last day of the week |
| `pageup`, `pagedown` or single chevrons | Page by month |
| `yearup`, `yeardown` or double chevrons | Page by year |
| `press`, `enter`, `space` or tap a date | Commit the focused or tapped date |

## Choosing a range

Press **R** or tap the Range switch. Pick two dates in either order, or
pick the same day twice. A paste such as `paste 2024-03-04` also counts
as one pick. Each mode remembers its own committed value.

After the first pick, hover previews a teal span without moving focus.
Leaving the grid restores the keyboard preview. Moving focus clears
hover. Shift with arrows, Home, End or Page Up/Down starts a preview at
focus or adjusts the focused endpoint of an existing range. The opposite
endpoint stays fixed. Enter commits at focus. Escape or switching modes
cancels the preview and restores the previous focus, month and selection.

In range mode the example strikes out weekends and February 14, 2024.
These days can receive focus and lie inside a range, but cannot be picked
as endpoints. Focus on one collapses the keyboard preview to the anchor.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery tree calendar tap 76 307 tap 354 256 tap 270 185
out/gallery tree calendar r enter move 270 185
out/gallery tree calendar r shift+right shift+down enter
out/gallery tree calendar r enter right right move 438 112
out/gallery tree calendar r shift+right enter tap 270 112 pagedown move 270 112 escape
```

The commands show a reversed pick, a hover preview, extension through
March 8, a disabled Saturday and restoration of February 29–March 1.
Replace `tree` with `png` and redirect to a file to see each frame.

## Using the [module](../src/calendar.oil)

Dates are unsigned `YYYYMMDD` integers from `10101` to `99991231`.
`calendar_date(year, month, day)`, `calendar_add_days(date, n, back)` and
`calendar_add_months(date, n, back)` return zero for invalid dates or
overflow. Set `back` to subtract. Month shifts clamp the day to the last
day available. `calendar_weekday(date)` numbers Sunday through Saturday
from 0 to 6 and returns 7 for invalid input. `calendar_grid(date, first, i)`
maps indices 0–41 in row order to six weeks covering the month, returning
zero outside the civil domain or for invalid arguments.

After creating a surface, call
`calendar_init(base, focus, selected, today, first, low, high, x, y)`.
Reserve eight cells starting at `base` (41000–48992). The 328 × 304 picker
must fit at `x, y`. Set `first` to a weekday number. Use zero to omit
`selected` or `today`. Focus and selection must fit the inclusive limits.
Invalid setup returns false and preserves existing state.

Use `calendar_key(base, key, allowed)`, `calendar_tap(base, x, y, allowed)`
or `calendar_apply(base, date, commit, allowed)`. Success returns the
focused date. Errors 1, 2 and 3 indicate denial, a miss or unavailable
target, and invalid input respectively. Keyboard navigation clamps at
the limits. Read `calendar_focus(base)` and `calendar_selected(base)`.
`calendar_paint(base)` draws the widget. `calendar_tree(base)` writes a
JSON group with the ISO selection, navigation buttons and a grid with
weekday headers, date keys, bounds, focus, selection and current-day state.

To offer ranges, reserve **15 cells** instead (base 41000–48985) and call
`calendar_configure_ranges(base, a, b, weekdays, blocked)` after setup.
Pass two enabled endpoints or two zeros. Set weekday bits from Sunday
(1) through Saturday (64) and pass one extra excluded date or zero.
Invalid configuration changes nothing. Successful configuration starts
in single mode. Send `r` through `calendar_key` to switch. Forward pointer
motion to `calendar_hover(base, x, y, inside, allowed)` for a repaint flag.

`calendar_selected` retains the single date. Read `calendar_range_start`
and `calendar_range_end` for the inclusive committed interval, or
`calendar_active_start` and `calendar_active_end` for the displayed span.
`calendar_anchor` returns zero between edits. In range mode the tree's
`value` is null or an ISO start/end pair. During a pick, `preview` and
`anchor` describe the draft. Only the anchor reports selected until
commit, when all included cells do. Their `rangeRole` is start, middle,
end or single.

This subset follows Rune’s [month grid](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/date_time/calendar.rs),
[picker navigation](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/date_time/picker_state.rs)
and [range state](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/date_time/range.rs).
Shift extension and focus restoration are local choices. The example uses
English labels and fixed exclusions. Popovers, arbitrary disabled-date
predicates and native accessibility adapters remain outside this example.
