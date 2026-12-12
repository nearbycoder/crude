# Sortable data grid

The [departures example](../examples/table.oil) starts with ten trains sorted
by minutes until departure. Six are visible. The header stays in place while
the body scrolls. The outline shows
focus and the filled row shows selection.

| Input | Effect |
| --- | --- |
| Arrow keys | Move by one cell without wrapping |
| `home` / `end` | First / last column |
| `pageup` / `pagedown` | Move by the visible row count |
| `tab` / `back` | Switch between the header and the remembered body cell |
| `press` / `enter` or tap | Select a body row or cycle a sortable header |
| `sort` | Cycle the active column and clear other sort keys |
| `m` | Add the active column as a tie breaker, reverse it, then remove it |
| Drag an internal header divider | Resize its two neighbors within their content limits |
| `ctrl+left` / `ctrl+right` | Move the active column's right divider by up to eight pixels |
| `alt+left` / `alt+right` | Move the focused column one place, including its width and sort state |
| Wheel over the table | Scroll rows independently of selection and focus |
| `d` | Delay the selected train by ten minutes and reapply the sort |
| `escape` | Cancel a resize or clear row selection |

The [replay](../tests/table.replay) sorts by track, returns to the body,
pages down and selects Belmont. The scrollbar is a position indicator.
Body navigation reveals the cursor again after scrolling it out of view.
Header numbers show priority when multiple sort keys are active.

Each command starts a fresh scene. In order, these move the first divider,
sort by track then decreasing minutes, scroll three rows, move Train to
the end and delay train 107 twice after moving Due Min.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree table grab 192 80 move 176 90 release 176 90
out/gallery tree table tap 310 80 right m m
out/gallery tree table wheel 180 150 0 -12.5 wheel 180 150 0 -95.5
out/gallery tree table tab right alt+right alt+right
out/gallery tree table end alt+left d d
```

The last command keeps `grid-cell-107-3` active at its new position in the
sixth body row and third column. Its value changes from 3 to 23.

## API

Call `table_init(base, slots, x, y, columns, rows, visible)` after creating
the surface. Reserve a disjoint span within cells 41000 through 48999.
Use `table_size(columns, rows)` to calculate slots and
`table_fits(base, slots, columns, rows)` to check the reservation. Recalculate
fixed reservations for the additional three cells plus four per column.
Declare 1–32 columns and 0–340 rows, subject to capacity. Request at least
one visible row. The header is 32 pixels high and each body row is 36.

1. Add each `table_column(base, label, pixelWidth, numeric, sortable)`.
2. Start each `table_row(base, id)` with a unique positive 32-bit ID. Append
   one `table_text(base, text)` or `table_number(base, unsigned32)` per column.
3. Use `table_paint(base)` and `table_tree(base, name)`. The JSON grid contains
   full counts, a header and visible rows with one-based indices, stable keys,
   bounds, sort priority, resizing state and selection. Row count includes
   the header. An offscreen body cursor retains `cursorId` and `activeColumnId`
   but has no visible `activeDescendant`.

Text and labels accept up to 20 printable ASCII bytes excluding double quotes
and backslashes. Use the Crude font's supported characters for display.
Names and headers must be nonempty. Width must fit both the header
(38 + 6 per character) and values (24 + 12 per character). Invalid construction
stops the program. Reinitialize to replace the full data set.

Pass `allowed` last to `table_key(base, key, allowed)`,
`table_tap(base, x, y, allowed)`, `table_select(base, id, allowed)` and
`table_sort(base, column, allowed)`. Success returns the body cursor ID,
or zero on an empty grid. Errors are denial (1), miss or unavailable action
(2), and invalid input or phase (3). Model indices are zero-based.
Read `table_cursor_id`, `table_selected_id` (zero for none), `table_top`,
`table_row_id(base, position)` and `table_direction(base, column)` for state.

- `table_column_id(base, position)` maps a visual position to the declaration
  index used by column APIs, `columnId` and cell keys. `columnIndex` follows
  visual order and starts at one.
- `table_cycle_sort(base, column, additive, allowed)` preserves the other
  keys when additive. `table_priority(base, column)` returns one for the
  primary key and zero for an unsorted column.
- `table_pointer(base, phase, x, y, allowed)` accepts `down` within five pixels
  of an internal header edge, then `move`, `up` or `cancel`. The total width
  stays fixed. `table_wheel(base, x, y, dy, allowed)` accumulates vertical
  [gallery deltas](gallery.md) in 36-pixel rows, rounded to the nearest row.
- `table_update_number(base, id, column, value, allowed)` replaces a numeric
  field by row ID. Values must fit the current width and unsigned 32-bit range.

## Scope

The [Rune table state](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table/state.rs)
and [headless tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table/tests.rs)
inform the sort cycle and grid semantics. Direction cycles from declaration
order (0) to ascending (1), descending (2), then back. Numeric and
case-insensitive ASCII sorts keep ties in declaration order. Both cursor
and selection follow row IDs. Multi-key sorting and the delay action are
Crude extensions. This grid uses bounded in-memory data, keyboard column
reordering and single-row selection. Pointer reordering, column hiding,
multi-selection and lazy loading remain outside this subset.
