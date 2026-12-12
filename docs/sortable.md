# Sortable lists

Reorder the [Night Shift playlist](../examples/sortable.oil). The following
two edits move After Hours from second to fourth. Both leave it focused.
The keyboard edit also produces a spoken-text announcement in the tree.

```sh
out/gallery tree sortable tap 184 136 space down down enter
out/gallery tree sortable grab 40 136 move 40 240 release 40 240
out/gallery png sortable grab 40 136 move 40 304 at 0 at 50 at 100 at 150 > edge.png
```

- Tap a track or use Up, Down, Home or End to focus it. Tab and Shift+Tab
  cycle through enabled tracks. Station ID cannot be picked up. Other
  tracks can move past it, changing its position.
- Space, Enter or `press` lifts the focused track. Move the amber insertion
  line with Up, Down, Home or End. Page Up and Page Down move it by the
  current number of visible rows, including clipped rows. The destination
  stays in range and scrolls into view. Press Space or Enter again to drop.
  Escape restores the original focus and scroll position. Use Alt+Up or
  Alt+Down in the X11 gallery to move the focused track one slot immediately.
  Replay the same shortcuts with `alt+up` and `alt+down`.
- Drag a dotted grip. Sea Glass and Half Light have right-side grips.
  Other unlocked tracks use the left edge. Tapping the body focuses the
  track. Dragging floats a copy at the point you grabbed, clamped to the
  list. Release to drop or Escape to cancel.
- Hold at the viewport edge to scroll. The bars beside the scrollbar mark
  the edge bands. Before dragging, press S or tap the footer control for
  fine scrolling (28 pixels, 30–240 px/s). Repeat to restore normal speed.

Try these after building with `tools/build-gallery.sh out/gallery`.

```sh
# Fine mode advances 24 pixels in 100 ms. Omit s for 60 pixels.
out/gallery tree sortable s grab 40 136 move 40 304 at 0 at 50 at 100
# The 56-pixel Sea Glass row keeps its height in fifth position.
out/gallery tree sortable tap 184 228 alt+down
# Grab eight pixels below the row top. dragPreview now starts at y=194.
out/gallery tree sortable grab 40 120 move 210 202
# Move Sea Glass to the top using the right grip.
out/gallery tree sortable grab 438 228 move 38 85 release 38 85
# Move After Hours from second to seventh in one page.
out/gallery tree sortable down space pagedown enter
```

## Model

Reserve `sortable_slots(capacity)` disjoint cells per list in 41000–48999.
Capacity is 1–512. The [Oil module](../src/sortable.oil) stores stable
unsigned IDs, geometry and disabled flags. The caller keeps labels and other data
keyed by ID. This example reserves 40 cells and uses vertical 40-pixel
rows with 24-pixel grips.

```oil
sortable_init(41000, 4, 20, 64, 400, 120, 40, 24, false);
let first = sortable_add(41000, 17, false);
let second = sortable_add(41000, 42, true);
let third = sortable_add(41000, 93, false);
```

The arguments after capacity are x, y, width, height, pitch, grip size
and horizontal orientation. The viewport must fit within 65535 on each
axis and contain at least one slot. Grips default to the leading cross-axis
edge, up to the full width (height for horizontal lists). Horizontal lists
use Left and Right. Initialization resets the entire allocation. Add rows
while idle. Each successful add returns its zero-based index.

- To customize a row while idle, call
  `sortable_layout(b, index, size, inset, grip, allowed)`. Size is the
  height (width for horizontal lists), from 1 through the viewport extent.
  The grip starts `inset` pixels from the cross-axis origin and must have
  positive width within the row. All three values follow the ID. Read them
  with `sortable_size`, `sortable_inset` and `sortable_grip` at `(b, index)`.
  `sortable_start(b, index)` sums preceding sizes in content pixels.
  Pass the count for the total extent. `sortable_limit(b)` gives maximum scroll.
- Read `sortable_count(b)`, `sortable_id(b, index)`, `sortable_find(b, id)`,
  `sortable_disabled(b, index)`, `sortable_focus(b)` and `sortable_offset(b)`
  for layout. A missing index is 512. Use `sortable_focus_at(b, index, allowed)`
  for addressed focus. `sortable_set_disabled(b, index, disabled)` cancels
  an active gesture when a row becomes disabled and repairs focus.
- Configure an idle list with
  `sortable_options(b, mode, scroll, cancel_cross, limit)`. Keyboard mode
  0 is standard, 1 allows only Alt+Arrow reordering, 2 disables keyboard
  reordering. The defaults are mode 0, scrolling on and cross-axis
  cancellation off. If enabled, exceeding the limit from the press point
  hides the target and cancels on release. Moving back inside restores it.
- Send `sortable_key(b, key, allowed)` or
  `sortable_pointer(b, phase, x, y, allowed)`. Use `tap` for immediate
  focus or `down`, zero or more `move` samples, then `up` or `cancel`.
  `sortable_cancel(b, allowed)` cancels either gesture. A host that emits
  clicks after a drag can call `sortable_take_swallow_click(b)` once
  before dispatching that click.
- The event result is `ok(newIndex)` on a real reorder and `ok(512)`
  for other handled events. Denial or a disabled source returns `err(1)`,
  missing targets and handle misses return `err(2)`, and conflicting or
  invalid events return `err(3)`. Duplicate IDs and capacity overflow
  also return `err(3)`. Denied events never mutate the model.
- `sortable_move(b, id, to, allowed)` directly moves an enabled item,
  clamping the destination to the last position. Compare
  `sortable_changes(b)` across calls. Only a committed order change
  increments it and replaces `sortable_changed_id(b)`, `sortable_from(b)`
  and `sortable_to(b)`. The destination is zero-based after removal.
- `sortable_phase(b)` is idle (0), pressed (1), dragging (2) or keyboard
  lifted (3). Focus identifies the source. Preview reads from
  `sortable_target(b)` and leaves the order intact. `sortable_gap(b)`
  is the insertion edge in the original layout, or 512 for a missing or
  unchanged destination. During phase 2, `sortable_ghost(b)` returns the
  preview's main-axis origin in viewport **screen coordinates**. The
  tree reports its bounds separately from the source slot.
  The last keyboard or direct-move announcement
  uses `sortable_notice_kind(b)` (0 none, 1 lift, 2 move, 3 drop, 4 cancel),
  `sortable_notice_id(b)` and `sortable_notice_index(b)`. The scene exposes
  this as text and uses one-based positions in its accessible list.
- Set `sortable_edge(b, band, slow, fast, allowed)` while idle. The band
  in pixels and speeds in px/s accept 0–65535 with `slow <= fast`.
  A zero band or maximum speed stops scrolling. The separate scroll switch
  in `sortable_options` preserves this configuration.
- Call `sortable_tick(b, ms)` with absolute monotonic milliseconds. The
  first active tick starts the clock. Subsequent ticks advance at most
  50 ms each and return true on a whole-pixel change. Hold at an edge
  across multiple ticks to exercise scrolling in a replay.

## Reference and scope

The [headless tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/sortable/tests.rs)
inform the [Oil tests](../tests/sortable.oil), including four-pixel
Euclidean slop, midpoint ties, post-removal destinations, cancellation
and click suppression. The [kit pointer handler](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/sortable/machine/pointer.rs)
refreshes the target after scrolling and on release. Crude also counts
travel on release so a replay can omit intermediate moves.

The [headless scroll defaults](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/sortable/auto_scroll.rs)
use a 48-pixel band capped at 40% of the viewport, a quadratic ramp from
60 to 600 pixels per second and the 50 ms time cap. Oil rounds travel to
thousandths of a pixel and uses whole pixels for hit testing and painting.

The scene uses Rune's [clamped ghost](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/sortable/ghost.rs)
and [per-item grip](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/sortable/drag_handle_tests.rs)
behaviors. Focus stays on the list item, with grip labels and clipped
bounds in the tree. Paging adapts Rune's [virtual row step](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/sortable/virtual_rows/measure.rs)
to a flat list with explicit sizes. Crude scans up to 512 rows and restores
the viewport on cancel. Virtualization, multiple selection, cross-group
moves, nesting and native live-region delivery remain outside scope.
