# Grid

[Field Atlas](../examples/grid.oil) places five landscapes on four columns
and three rows. `tab` and `back` cycle focus in insertion order. `home` and
`end` jump to the first and last plates. `press` expands or restores the
focused plate. Tapping a plate focuses and activates it. Replay
`tap 310 180 tab press` to expand Tide, move focus to Dusk and expand Dusk.
`escape` restores the original layout and keeps focus.

Tap the numbered buttons or use keys `1`–`5`. The tree includes the
controls, placement mode, density, and each plate's area and child bounds.

| Control | Effect | Try after building the gallery |
|---|---|---|
| 1 Auto | Switch between the original sheet and automatic placement with mixed spans | `out/gallery tree grid 1 tab press` |
| 2 Dense | Backfill holes. Tide moves up to row 0 | `out/gallery tree grid 1 tap 280 35 end` |
| 3 Col | Fill down columns. With dense packing, Dusk backfills column 2 in row 0 | `out/gallery tree grid 1 2 3 back press` |
| 4 Cap | Limit the expanded plate's first column to 84 px and first row to 60 px. With no expansion, cap column and row 0 | `out/gallery tree grid 1 end press 4` |
| 5 Align | Cycle the focused plate through start, center, end and stretch on both axes | `out/gallery tree grid 5 5 tap 100 120` |

Dense and Col turn on Auto if needed. Turning off Auto clears both.
The darker area around a smaller plate stays reserved and ignores taps.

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
   `grid_track_range(base, isRow, index, minimum, limit, share)` adds a
   maximum of 1–2048 pixels at least as large as the minimum.
   `grid_track` clears that cap. Either edit invalidates resolved bounds.
3. `grid_place(base, column, row, columnSpan, rowSpan)` appends one item.
   Spans must be positive, fit and avoid occupied cells. Items reserve
   their full rectangles including internal gaps. Placement preserves
   track sizes.
4. `grid_auto(base, columnSpan, rowSpan, columnFlow, dense)` tries the
   first free rectangle in row order or, with `columnFlow`, column order.
   Sparse scans start just after the last automatic item's origin in
   the chosen order. Explicit placements leave that cursor alone. Dense
   scans restart at the top left. An exhausted scan fails without wrapping.
5. `grid_layout(base, x, y, width, height)` resolves both axes. Call it
   again to resize. After subtracting gaps and fixed sizes, each axis
   divides the remaining space by weight, redistributing shares as tracks
   reach their limits. Cumulative boundaries round to the nearest pixel
   with ties up. Exhausted tracks leave trailing slack. A box that exceeds
   the surface or cannot fit every minimum fails.
6. `grid_align(base, item, width, height, horizontal, vertical)` applies
   immediately and survives resize. Use `grid_stretch()` (default),
   `grid_start()`, `grid_center()` or `grid_end()` independently.
   Preferred sizes are capped by the available area. Pass up to 2048 ×
   2016 pixels, positive on each non-stretch axis. Centering leaves any
   odd extra pixel at the end.

Failed edits return false and leave the grid unchanged. `grid_count(base)`
gives the item count. For item `i`, fields 0–3 of `grid_spec(base, i, field)`
are column, row and their respective spans. `grid_area(base, i, field)`
and `grid_bound(base, i, field)` give x, y, width and height of the reserved
area and aligned child respectively. Invalid reads and unresolved bounds
return zero. `grid_hit(base, x, y)` checks child bounds including the top
and left edges, excluding the bottom and right edges. A miss returns 512.

The integer model draws on Rune's
[GridTrack](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/layout.rs)
and [flow and alignment options](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/layout/place.rs).
It uses fixed track counts, caller-supplied child sizes and pixel limits
on weighted tracks. Implicit tracks, overlap, intrinsic measurement and
baseline alignment remain outside this subset. [Tests](../tests/grid.oil)
include both dense and sparse cases from Rune's
[placement tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/grid_tracks_tests.rs),
competing track limits, alignment, permissions and pixels.
