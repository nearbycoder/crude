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

This subset follows Rune’s [month grid](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/date_time/calendar.rs)
and [picker navigation](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/date_time/picker_state.rs).
It supports a standalone single-date picker with English labels and an
explicit today marker. Range selection, popovers, custom disabled-day
predicates and native accessibility adapters are outside this example.
