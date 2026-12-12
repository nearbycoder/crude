# Solar log

The [spreadsheet scene](../examples/spreadsheet.oil) shows synthetic hourly
power readings for 2,048 solar arrays across eight sites. Site and unit stay
on the left while the 254 hourly columns scroll. The header stays above
eight visible rows. A mint outline marks the active cell. A darker fill
marks the inclusive selection rectangle.

```sh
out/gallery tree spreadsheet tap 195 78 pagedown end shift+left shift+up
out/gallery png spreadsheet grab 245 79 release 269 40 tap 288 328 > hours.png
out/gallery tree spreadsheet grab 195 78 move 355 78 release 355 78
out/gallery tree spreadsheet alt+right alt+right
out/gallery tree spreadsheet grab 482 102 release 482 206 tap 482 280
out/gallery tree spreadsheet grab 195 106 move 475 317 at 400
```

| Input | Result |
| --- | --- |
| Tap a cell or use the arrows | Select one cell, revealing it on both axes |
| Drag across cells | Extend from the pressed cell, holding near an edge to scroll |
| Home / End | First / last column in this row |
| Page Up / Page Down | Move eight rows |
| `ctrl+home` / `ctrl+end` | First / last cell |
| Add Shift to navigation, e.g. `shift+up` or `ctrl+shift+end` | Extend from the anchor |
| Tap a header or use Enter on a cell | Sort by that column, cycling ascending, descending, source order |
| Drag an hour header | Preview the insertion point in amber and release to move the column |
| `alt+left` / `alt+right` | Move the active hour one slot and reveal it |
| Drag the last eight pixels of a header | Resize from 60 to 140 pixels |
| Drag the bottom thumb or tap its track | Pan horizontally without moving selection |
| Drag the right thumb or tap above or below it | Scroll vertically or page by eight rows without moving selection |
| Escape during capture | Discard a header preview or restore selection, widths and scroll position |

Site and Unit stay in their original slots. Drag an hour more than four
pixels horizontally to start reordering. Its midpoint must cross the
neighbouring header's midpoint. Returning to the starting slot after a drag
leaves the sort unchanged. A click within four pixels still sorts.

For range selection, hold within 12 pixels of a body edge or just to the
right of the frozen divider. Every 80 ms the viewport moves one row or
24 horizontal pixels, on both axes at a corner. The pointer continues
to select the cell beneath it as the viewport moves. The final example
above advances five rows and 120 pixels while keeping the anchor at
row 0, column 2. Move inside to pause, release to finish or Escape to undo.

The desktop host and headless replay both support Alt with either arrow.
Other modified key names above are shown in replay syntax.
The [replay](../tests/spreadsheet.replay) sorts by hour one, pages down,
jumps to the final hour and selects a two-by-two rectangle.

## Using the model

Build [the Oil module](../src/spreadsheet.oil) after the standard gallery
modules through `slider.oil`. All indices are zero-based. A caller supplies
storage, data, labels and a renderer. The model needs no active surface.

1. Check `spreadsheet_fits(base, slots, rows, cols)`. Reserve
   `spreadsheet_size(rows, cols)` cells (26 + rows + columns) in 41000..48999.
   Call `spreadsheet_init(base, slots, rows, cols, frozen, view, page, low, w, high)`.
   Supply at least one column, zero or more rows, a leading frozen count,
   viewport width in pixels up to 2,048 and a positive page size in whole rows.
   Widths satisfy `1 <= low <= w <= high`. The viewport must accommodate all
   frozen columns and one scrolling column, if present, at maximum width.
   Invalid construction stops the program.
2. Render the fixed header and body rows in
   `[spreadsheet_top(b), spreadsheet_row_limit(b))`. For each strip visit
   `[0, spreadsheet_frozen(b))` and
   `[spreadsheet_first(b), spreadsheet_limit(b))`. Use `spreadsheet_id(b, row)`
   and `spreadsheet_column_id(b, col)` for immutable source indices.
   Use these IDs for values, labels and sort keys. Hit-test with
   `spreadsheet_hit(b, local_x)`, which returns the column count on a miss.
   Use `spreadsheet_left` for the clipped left edge and `spreadsheet_right`
   for the actual right edge, clipping at `spreadsheet_view(b)`.
3. Use `spreadsheet_key(b, key, rtl, allowed)` or
   `spreadsheet_select(b, row, col, extend, allowed)`. Both return the
   active source row. RTL reverses horizontal arrows, including Alt. Read
   `spreadsheet_row`, `spreadsheet_col`, `spreadsheet_anchor_row`,
   `spreadsheet_anchor_col` and `spreadsheet_selected(b, row, col)`.
   The initial selection is (0, 0) when rows exist.
4. `spreadsheet_scroll(b, x, top, allowed)` clamps the pixel offset and
   first row independently. `spreadsheet_resize(b, col, width, allowed)`
   updates the cumulative widths and returns the clamped width.
5. `spreadsheet_reorder(b, from, to, allowed)` moves between display slots,
   returning the destination. The width, sort direction and both selection
   endpoints follow their column IDs. The columns between endpoints can
   change. Direct moves involving frozen slots or an active capture return
   `err(3)`. Alt at a boundary is a no-op.
6. For sorting, reserve a separate `spreadsheet_sort_size(rows)` cells
   (twice the row count plus 256). Put unsigned 32-bit sort keys in the
   first `rows` cells in **source order**. Call
   `spreadsheet_sort(b, col, keys_base, keys_slots, allowed)`.
   The returned direction is 1 ascending, 2 descending or 0 unsorted.
   Equal keys keep source order in both directions. The anchor and active
   cell follow their source IDs. The rows between them can change.

### Captured input

Start with `spreadsheet_begin(b, mode, point, row, col, allowed)`, then
call `spreadsheet_drag(b, point, row, col, travel, release, allowed)` with
the current pointer and hit cell. Finish with release or cancel through
`spreadsheet_restore(b, allowed)`. During capture dispatch only drag,
clock and cancellation events.

| Mode | Input |
| --- | --- |
| 1 | Resize from the original x and width |
| 2 | Extend selection to the current row and column |
| 3 | Drag the horizontal thumb with x |
| 4 | Press or drag a scrolling header with x |
| 5 | Drag the vertical thumb with y |

For either thumb, travel is the track length less thumb length in pixels
(1..2048). For mode 4, `spreadsheet_preview(b)` returns the column count
until a drag starts, then the proposed destination. Only release commits
the move. The scene handles a click by sorting after capture ends.

For mode 2, call `spreadsheet_range_tick(b, x, y, pitch, elapsed)` with
the latest pointer relative to the body, the row height in pixels (1..2048)
and elapsed milliseconds. The scene converts its absolute clock into
deltas. A tick returns true when it scrolls and recomputes the active cell.
Even a large time jump takes a single hit test.

Denial returns `err(1)` before mutation. Misses return `err(2)`, including
pointer presses routed to tap. Invalid events and sort inputs return
`err(3)`. The scene uses 41000..43329 for the model, 43330 for its clock
and 44000..48351 for sort inputs and scratch. Painting and tree output
visit visible cells only.
A column search takes 13 binary steps. Resizing updates a suffix of the
column array. Each entry packs the cumulative right edge into 24 bits
and stores the column ID above it. Moving a column touches only the
crossed slots. Sorting runs four stable radix passes over the source rows.

The JSON grid counts the header as row one. Row keys use source indices.
Header and resize keys use the source column ID. Cell keys combine display
row and source column ID. Each `columnIndex` is a one-based display index.
`active`, `anchor`, `sortColumn` and `columnDrag` use zero-based display
coordinates. Read `activeColumnId`, `anchorColumnId` and `sortColumnId`
for stable identities. Both scrollbars report the thumb bounds and range.
Manual panning can hide the active cell. Its coordinates remain in `active`,
and `activeDescendant` is present only while both axes are mounted.

## Reference and limits

[Rune's table primitives](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table.rs)
and [builder tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table/tests.rs)
inform navigation, range selection, resize, reveal and accessible keys.
The [header gesture](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/containers/table/order.rs)
uses Rune's drag threshold, midpoint rule and release-time commit.
Fixed frozen slots, Alt shortcuts, scrollbar geometry and edge timing are
Crude choices. The model uses fixed row heights, integer pixels, a single
rectangle and static source indices. It omits editing, formulas, hidden
columns and platform-specific command modifiers.

Run the [standalone tests](../tests/spreadsheet.oil) with the
[locked compiler](../README.md#build). The optional reference comparison uses
Python 3.10+, rustc with edition 2024 support and the pinned checkout.
It compiles extracted pure functions with minimal event types and compares
1,000 mixed-width drops and resulting orders, handling and selection for
2,000 seeded keys, six width clamps and six sort directions. It does not
compare Rune rendering or its full runtime.

```bash
d=$(mktemp -d)
./oil build src/{surface,text,png,ui,widgets,list,slider,spreadsheet}.oil \
  examples/spreadsheet.oil tests/spreadsheet.oil -o "$d/sheet"
"$d/sheet"
OIL="$PWD/oil" python3 tests/spreadsheet-reference.py /path/to/rune-d14c951
```
