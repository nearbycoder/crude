# Solar log

The [spreadsheet scene](../examples/spreadsheet.oil) shows synthetic hourly
power readings for 2,048 solar arrays across eight sites. Site and unit stay
on the left while the 254 hourly columns scroll. The header stays above
eight visible rows. A mint outline marks the active cell. A darker fill
marks the inclusive selection rectangle.

```sh
out/gallery tree spreadsheet tap 195 78 pagedown end shift+left shift+up
out/gallery png spreadsheet grab 245 79 release 269 40 tap 288 328 > hours.png
out/gallery tree spreadsheet grab 194 106 move 25 158 release 25 158
```

| Input | Result |
| --- | --- |
| Tap a cell or use the arrows | Select one cell, revealing it on both axes |
| Drag across cells | Extend from the pressed cell, clamping to the viewport |
| Home / End | First / last column in this row |
| Page Up / Page Down | Move eight rows |
| `ctrl+home` / `ctrl+end` | First / last cell |
| Add Shift to navigation, e.g. `shift+up` or `ctrl+shift+end` | Extend from the anchor |
| Tap a header or use Enter on a cell | Sort by that column, cycling ascending, descending, source order |
| Drag the last eight pixels of a header | Resize from 60 to 140 pixels |
| Drag the mint thumb or tap its track | Pan horizontally without moving selection |
| Escape during capture | Restore selection, widths and scroll position |

Modified key names above are for headless replay. The desktop host can
deliver a smaller set of chords. The vertical rail indicates position.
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
   for the immutable source index. Look up a column with
   `spreadsheet_hit(b, local_x)`, which returns the column count on a miss.
   Use `spreadsheet_left` for the clipped left edge and `spreadsheet_right`
   for the actual right edge, clipping at `spreadsheet_view(b)`.
3. Use `spreadsheet_key(b, key, rtl, allowed)` or
   `spreadsheet_select(b, row, col, extend, allowed)`. Both return the
   active source index. RTL reverses horizontal arrows. Read
   `spreadsheet_row`, `spreadsheet_col`, `spreadsheet_anchor_row`,
   `spreadsheet_anchor_col` and `spreadsheet_selected(b, row, col)`.
   The initial selection is (0, 0) when rows exist.
4. `spreadsheet_scroll(b, x, top, allowed)` clamps the pixel offset and
   first row independently. `spreadsheet_resize(b, col, width, allowed)`
   updates the cumulative widths and returns the clamped width.
   For drag input call `spreadsheet_begin(b, mode, x, row, col, allowed)`
   with mode 1 for resize, 2 for selection or 3 for the horizontal thumb.
   Pass `spreadsheet_drag(b, x, row, col, travel, release, allowed)` the
   current pointer and hit cell. Thumb travel is the track width less
   thumb width, 1..2048 pixels. Finish with release or cancel through
   `spreadsheet_restore(b, allowed)`. Dispatch only drag events until done.
5. For sorting, reserve a separate `spreadsheet_sort_size(rows)` cells
   (twice the row count plus 256). Put unsigned 32-bit sort keys in the
   first `rows` cells in **source order**. Call
   `spreadsheet_sort(b, col, keys_base, keys_slots, allowed)`.
   The returned direction is 1 ascending, 2 descending or 0 unsorted.
   Equal keys keep source order in both directions. The anchor and active
   cell follow their source IDs. The rows between them can change.

Denial returns `err(1)` before mutation. Misses return `err(2)`, including
pointer presses routed to tap. Invalid events and sort inputs return
`err(3)`. The scene uses 41000..43329 for the model and 44000..48351 for
sort inputs and scratch. Painting and tree output visit visible cells only.
A column search takes 13 binary steps. Resizing updates a suffix of the
column array. Sorting runs four stable radix passes over the source rows.

The JSON grid counts the header as row one. Row keys use source indices,
cell keys use display coordinates and column indices are one-based. Manual
panning can hide the active cell. Its coordinates remain in `active`, and
`activeDescendant` is present only while the target is mounted.

## Reference and limits

[Rune's table primitives](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table.rs)
and [builder tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/table/tests.rs)
inform navigation, range selection, resize, reveal and accessible keys.
Horizontal virtualization, frozen panes and the numeric permutation are
Crude choices. The model uses fixed row heights, integer pixels, a single
rectangle and static source indices. It omits editing, formulas, column
reorder, auto-scroll during a drag and platform-specific command modifiers.

Run the [standalone tests](../tests/spreadsheet.oil) on Linux x64 with
`OIL` set to the host compiler. The optional reference comparison uses
Python 3.10+, rustc with edition 2024 support and the pinned checkout.
It compiles extracted pure functions with minimal event types and compares
handling and selection for 2,000 seeded keys, six width clamps and six
sort directions. It does not compare Rune rendering or its full runtime.

```bash
d=$(mktemp -d)
"$OIL" build src/{surface,text,png,ui,widgets,list,slider,spreadsheet}.oil \
  examples/spreadsheet.oil tests/spreadsheet.oil -o "$d/sheet"
"$d/sheet"
python3 tests/spreadsheet-reference.py /path/to/rune-d14c951
```
