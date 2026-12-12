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
  line with Up, Down, Home or End. Press Space or Enter again to drop.
  Escape restores the original focus and scroll position. The model also
  accepts `alt+up` and `alt+down` for immediate one-slot moves. The current
  X11 gallery key translator does not forward those chords.
- Drag a dotted grip in the leftmost 44 pixels of a row. Hold at the
  viewport edge to scroll. The track name and destination stay visible
  even when its original row scrolls away. Release to drop or Escape to
  cancel. A tap on the row body focuses it without starting a drag.

## Model

Reserve `sortable_slots(capacity)` disjoint cells per list in 41000–48999.
Capacity is 1–512. The [Oil module](../src/sortable.oil) stores stable
unsigned IDs and disabled flags. The caller keeps labels and other data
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
axis and contain at least one slot. Grips run along the leading cross-axis
edge, up to the full width (height for horizontal lists). Horizontal lists
use Left and Right. Initialization resets the entire allocation. Add rows
while idle. Each successful add returns its zero-based index.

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
  unchanged destination. The last keyboard or direct-move announcement
  uses `sortable_notice_kind(b)` (0 none, 1 lift, 2 move, 3 drop, 4 cancel),
  `sortable_notice_id(b)` and `sortable_notice_index(b)`. The scene exposes
  this as text and uses one-based positions in its accessible list.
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

This subset covers one item in one flat, uniform list per model. Focus
navigation, disabled rows and restoring the viewport on cancel are Crude
policies. Multiple selection, cross-group moves, nesting, variable slot
sizes, drag ghosts and native live-region delivery remain outside scope.
