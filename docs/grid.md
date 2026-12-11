# Grid

[Field Atlas](../examples/grid.oil) places five landscapes on four columns
and three rows. `tab` and `back` cycle focus. `home` and `end` jump to
the first and last tiles. `press` expands or restores the focused tile.
Tapping a tile focuses and activates it. `escape` restores equal tracks
and preserves focus. Replay `tap 310 180 tab press` to expand Tide,
move focus to Dusk and expand Dusk.

## Layout API

[The module](../src/grid.oil) uses the current surface for bounds checks.
Reserve a separate range of workspace cells for each grid within 41000
through 48999. Use zero-based item and track indices.

1. `grid_cells(columns, rows, capacity)` returns the required length, or
   zero for invalid counts. Allow 1–32 tracks per axis and 1–512 items.
   `grid_init(base, length, columns, rows, gapX, gapY)` starts an empty
   grid with equal shares. Gaps are whole pixels up to 2048 and 2016
   respectively.
2. `grid_track(base, isRow, index, minimum, share)` sets a row when
   `isRow` is true and a column otherwise. A zero share fixes the track
   at its minimum. Flexible tracks get at least one pixel. The minimum
   may be 0–2048 and the share 0–65535, with at least one positive.
   Changing a track invalidates the resolved bounds.
3. `grid_place(base, column, row, columnSpan, rowSpan)` appends one item.
   Spans must be positive, fit and avoid occupied cells. Items fill their
   rectangles, including internal gaps. Placement preserves track sizes.
4. `grid_layout(base, x, y, width, height)` resolves both axes. Call it
   again to resize. After subtracting gaps and fixed sizes, each axis
   divides the remaining space by weight, freezing undersized tracks at
   their minimum and redistributing the rest. Cumulative boundaries round
   to the nearest pixel with ties up. All-fixed axes leave trailing slack.
   A box that exceeds the surface or cannot fit every minimum fails.

These four mutators return false on failure and leave the grid unchanged.
`grid_count(base)` gives the item count. For item `i`, fields 0–3 of
`grid_spec(base, i, field)` are column, row and their respective spans.
`grid_bound(base, i, field)` gives x, y, width and height in the same
field order. Invalid reads and unresolved bounds return zero.
`grid_hit(base, x, y)` includes the top and left edges, excludes the
bottom and right edges and returns 512 on a miss.

The integer tracks model a subset of Rune's
[GridTrack](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/layout.rs).
Intrinsic sizing, implicit tracks, auto-placement, overlap and alignment
are outside this subset. [Tests](../tests/grid.oil) check exact geometry,
resizing, permission failures and pixels.
