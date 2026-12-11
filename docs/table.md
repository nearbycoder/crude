# Sortable data grid

The [departures example](../examples/table.oil) starts with ten trains sorted
by minutes until departure. Six are visible. The header stays in place while
the body scrolls to keep the keyboard cursor visible. The outline shows
focus and the filled row shows selection.

| Input | Effect |
| --- | --- |
| Arrow keys | Move by one cell without wrapping |
| `home` / `end` | First / last column |
| `pageup` / `pagedown` | Move by the visible row count |
| `tab` / `back` | Switch between the header and the remembered body cell |
| `press` / `enter` or tap | Select a body row or cycle a sortable header |
| `sort` | Cycle the active column directly |
| `escape` | Clear row selection |

The [replay](../tests/table.replay) sorts by track, returns to the body,
pages down and selects Belmont. The scrollbar is a position indicator.

## API

Call `table_init(base, slots, x, y, columns, rows, visible)` after creating
the surface. Reserve a disjoint span within cells 41000 through 48999.
Use `table_size(columns, rows)` to calculate slots and
`table_fits(base, slots, columns, rows)` to check the reservation.
Declare 1–32 columns and 0–340 rows, subject to capacity. Request at least
one visible row. The header is 32 pixels high and each body row is 36.

1. Add each `table_column(base, label, pixelWidth, numeric, sortable)`.
2. Start each `table_row(base, id)` with a unique positive 32-bit ID. Append
   one `table_text(base, text)` or `table_number(base, unsigned32)` per column.
3. Use `table_paint(base)` and `table_tree(base, name)`. The JSON grid contains
   full counts, a header and visible rows with one-based indices, stable keys,
   bounds, sort, selection and active descendant. Row count includes the header.

Text and labels accept up to 20 printable ASCII bytes excluding double quotes
and backslashes. Use the Crude font's supported characters for display.
Names and headers must be nonempty. Width must fit both the header
(38 + 6 per character) and values (24 + 12 per character). Invalid construction
stops the program. Reinitialize to replace the data.

Pass `allowed` last to `table_key(base, key, allowed)`,
`table_tap(base, x, y, allowed)`, `table_select(base, id, allowed)` and
`table_sort(base, column, allowed)`. Success returns the body cursor ID,
or zero on an empty grid. Errors are denial (1), miss or unsortable header
(2), and invalid key or column (3). Model indices are zero-based.
Read `table_cursor_id`, `table_selected_id` (zero for none), `table_top`,
`table_row_id(base, position)` and `table_direction(base, column)` for state.

## Scope

The [Rune table state](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table/state.rs)
and [headless tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table/tests.rs)
inform the sort cycle and grid semantics. Direction cycles from declaration
order (0) to ascending (1), descending (2), then back. Numeric and
case-insensitive ASCII sorts keep ties in declaration order. Both cursor
and selection follow row IDs. This implementation uses a bounded in-memory
permutation, fixed column widths and single-row selection. Multi-selection,
column resizing and reordering, and lazy loading are outside this subset.
