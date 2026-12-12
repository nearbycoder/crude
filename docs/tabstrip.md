# Field tapes

Open recordings in a horizontal tab strip. MIX stays in the leading pinned
partition. The selected recording controls a deterministic waveform preview.
No audio device or file is required.

```sh
out/gallery tree tabstrip right tap 265 88 end left
out/gallery png tabstrip grab 120 90 move 230 90 > preview.png
out/gallery tree tabstrip grab 120 90 release 230 90
out/gallery tree tabstrip grab 120 90 move 410 90 at 100 escape
out/gallery tree tabstrip grab 120 90 release 240 190
```

- Left, Right, Home and End select and reveal. Navigation wraps past the
  ends. Tap a tab to select it. The chevrons reveal clipped neighbors
  without changing selection.
- Tab and Shift+Tab (`back`) cycle through the selected tab and close
  buttons. Enter or Space activates the focus. Tap an X, use Delete or
  press Ctrl+W to close. A clipped X becomes available after reveal.
- Alt+Left and Alt+Right reorder by one slot. Alt+H and Alt+L work with
  the gallery's X11 keyboard mapping too. Drag a tab body to preview
  the drop position. Hold near an edge to scroll. Escape cancels.
- Release outside the lane to leave a `tearOut` request with an ID and
  release coordinates. The strip retains the tab. Escape dismisses the
  request. The example does not create windows or transfer recordings.

The first command closes TIDE and ends on GROVE. The third command moves
RAIN after TIDE, the same result as `alt+right` from the initial state.

## Caller-owned model

[tabstrip.oil](../src/tabstrip.oil) needs only the surface helpers for
arithmetic, cells and assertions. Build the [example](../examples/tabstrip.oil)
with the standard gallery control sources through slider. The model does
not allocate bytes or touch pixels.

```oil
tabstrip_init(41000, 8, 20, 240);
tabstrip_configure(41000, false, true, true, 40);
tabstrip_add(41000, 9, "Pin", 40, 0, false, false);
tabstrip_add(41000, 42, "Alpha", 100, 1, false, true);
tabstrip_add(41000, 31, "Beta", 120, 1, false, true);
let selected = tabstrip_select(41000, 42, true);
```

Reserve `tabstrip_slots(capacity)` consecutive cells within 41000..48999.
Capacity is 1..128. Invalid capacities return zero. Initialization clears
the whole allocation. Pass a base, capacity, viewport origin and positive
extent in pixels. Origin plus extent must fit in 65535.
`tabstrip_configure(base, manual, wrap, closeStops, crossLimit)` defaults to
automatic selection, wrapping, no close stops and unrestricted cross travel.
Configure and add only while idle. Invalid construction faults.

`tabstrip_add(base, id, label, pitch, lane, disabled, closable)` appends an
item. Give each live item a unique positive 32-bit ID, a printable ASCII
label of 1..32 bytes excluding quote and backslash, and a positive integer
pitch at most the viewport extent. Closable tabs require more than 26 pixels.
Lane zero denotes leading pins. Each contiguous run of equal lane numbers
forms a reorder partition. Use distinct numbers for adjacent groups. Closed
records are reusable. The first enabled tab starts selected.

All functions below have the `tabstrip_` prefix and take the base first.

| Query | Meaning |
|---|---|
| `count()`, `id(i)`, `index(id)` | Live count, stable ID at a zero-based position, or position by ID. Missing IDs return count. |
| `pitch(i)`, `lane(i)`, `disabled(i)`, `closable(i)` | Item configuration in current order. |
| `label(i)` | Address of the label length followed by one cell per byte. Read while the item is live. |
| `selected()`, `focus()`, `on_close()` | Selected and focused IDs, zero if absent, and whether focus is on the close button. |
| `edge(i)`, `offset()`, `limit()` | Content edge before item i (count gives the end), scroll offset and maximum offset. |
| `hit(along)`, `close_visible(i)`, `close_hit(i, along)` | Hit index or count, full close visibility and close hit within the hit tab. |
| `phase()`, `dragged()`, `target()` | Idle 0, pressed 1, dragging 2 or outside 3. Both indices use count for absent. |

Event functions take `allowed` last. Denial returns `err(1)` before mutation.
Disabled or prohibited actions also return 1, misses return 2, and invalid
keys or capture sequences return 3. Success carries the affected ID or
zero for scrolling, capture or a consumed no-op.

- `select(id, allowed)`, `close(id, allowed)` and `reorder(id, to, allowed)`
  take a stable ID. The destination is a post-removal index. A committed
  move focuses and selects the moved item. Closing the selected tab prefers
  the first enabled item to its right, then the nearest enabled item to its
  left. Closing another tab keeps selection. Close returns focus to selection.
- `key(name, allowed)` accepts the lowercase names above, `press` and `space`.
  Manual mode separates navigation from activation. `scroll(back, allowed)`
  reveals the previous or next clipped item. For layout, `reveal(i)` brings
  a valid index fully into view while idle.
- Check the cross-axis band on tap and down. Pass viewport-space coordinates
  to `tap(along, allowed)` or `pointer(phase, along, cross, allowed)`.
  A down miss lets the host try tap. Once captured, forward move, up and
  cancel even outside the band. Up samples the final position. A press on
  the same body selects it on release. Hosts that also synthesize clicks
  can consume `take_swallow()` once after a drag.
- Travel of at least four pixels promotes a press to a drag. Crossing
  a neighbor's midpoint, including equality, changes the proposed slot.
  `scroll_drag(elapsedMs)` advances edge scrolling by up to 50 ms per call
  and reports offset changes. Escape, cancellation and outside release
  restore the original scroll. Only an in-lane drop can reorder.
- Outside means beyond the configured cross limit or farther than one
  dragged pitch past a partition's travel bound. `tear()` returns the latest
  pending ID or zero. Read `tear_along()` and `tear_cross()` while pending,
  then consume with `take_tear()`. Explicit cancellation creates no request.

## Reference and tests

The model follows the single-tab path of Rune
[d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/tab_strip).
It uses numeric IDs, horizontal keyboard navigation, prepartitioned lanes
and integer pixels. Edge speeds and zone widths round down. Reveal controls,
the tear request and focus after edits are host choices. There is no
group-range normalization, whole-group drag, width negotiation, vertical
or RTL keyboard mode, hover state or native accessibility bridge.

[Oil tests](../tests/tabstrip.oil) exercise the model, input and pixels.
For a focused independent comparison with Rust installed, run
`python3 tests/tabstrip-reference.py /path/to/rune` with that checkout and
`OIL` set to the host seed. The script compiles the reference close helper
and drag state in a temporary directory. It compares 80 enabled close cases
and 10,256 integer drag samples for one four-tab strip, covering phase and
target. In Rune's drag fixture, moving 120 points left at the start of a
partition with pitch 100 produces no target in the implementation. Its test
expects slot 1. This port follows the implementation and permits re-entry.
