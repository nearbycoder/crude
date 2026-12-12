# Dialog

[Snapshots](../examples/dialog.oil) opens a 384 × 192 confirmation panel on
a 496 × 368 surface. Tap a row, or use Tab and Shift+Tab (`back`) to select
it and Enter (`press` or `enter`) to open. Only Archive or Restore changes
a snapshot. The [original replay](../tests/dialog.replay) selects Archive
for Glacier with `tap 397 246 back`. Append `press` to archive it and
`press back press` to restore it.

## Controls and Rune parity

The examples below start from a fresh scene. Coordinates are local to the
scene. In the gallery preview add 272 to x and 88 to y.

| Change | Interaction | Gallery replay |
| --- | --- | --- |
| 01 Move | Drag the header anywhere except Close. The original grab point tracks the pointer even after hitting an edge. | `press grab 120 120 move 900 700 release 140 100` |
| 02 Resize | Drag the 16 × 16 lower-right grip. The upper-left corner stays fixed. | `press grab 432 272 release 452 302` |
| 03 Cancel or release | Escape or pointer cancellation rolls back a capture and leaves the panel open. Releasing outside commits the final clamped position or size. | `press grab 432 272 move 600 500 escape` or `press grab 120 120 release 900 700` |
| 04 Non-modal | Press M (`m`) on a row to open without a scrim or focus trap. Activate an exposed row to change the pending target. | `m tap 36 210 tab` |
| 05 Scroll | Drag the body up or down, or use Up, Down, Page Up, Page Down, Home and End with a panel button focused. The footer stays pinned. | `press grab 180 170 release 180 120` or `press end` |

A modal opens on Close, dims the background and marks the rows inert.
Tab and Shift+Tab cycle through Close, Cancel and Confirm. A backdrop
tap dismisses when enabled and never activates the row behind it. Closing
restores the trigger's focus.

A non-modal opens with the row still focused. Tab visits both rows and
all three dialog buttons. Traversal alone leaves the pending target
unchanged. Outside presses reach exposed rows and leave the panel open.
Panel whitespace blocks click-through. Dismissal keeps the most recent
background focus. In both modes, dragging and pressing static content
preserve focus. Escape without a capture, Close and Cancel dismiss.

## Using the Oil module

1. Reserve `dialog_cells()` consecutive cells (16) within 41000–48999.
   Initialize with `dialog_init(base, trigger)`. Use
   `dialog_set_trigger(base, id, allowed)` to move focus while closed.
   The example uses 41000–41015 and two archive flags at 41016–41017.
2. Call `dialog_open_panel(base, trigger, outside, backgrounds, detail, allowed)`.
   Set `backgrounds` to zero for a modal or to the number of background
   controls for a non-modal with zero-based IDs. Only a modal uses
   `outside` for backdrop dismissal. Each open resets position, size and
   scroll. Keep the surface at least 384 × 192 throughout.
3. Route `down`, `move`, `up` and `cancel` through
   `dialog_pointer(base, phase, x, y, allowed)`. On a down miss (`err(2)`),
   use the host's normal tap path. Once captured, route all moves and
   the final up or cancel, including outside the panel. Forward focus
   loss as cancel. `dialog_capture(base)` returns 0 idle, 1 move, 2 resize
   or 3 scroll. Use `dialog_left`, `dialog_top`, `dialog_width` and
   `dialog_height` with the base to read live bounds.
4. Route keys, taps and explicit actions through `dialog_key(base, key, allowed)`,
   `dialog_tap(base, x, y, allowed)` and `dialog_action(base, button, allowed)`.
   While `dialog_active(base)`, only pass taps to the background when
   `!dialog_modal(base)`, outside `dialog_contains(base, x, y)` and idle.
   Use `dialog_retarget(base, id, detail, allowed)` on background activation.
   `dialog_focus(base)` gives the focused button (0 Close, 1 Cancel, 2 Confirm)
   when `dialog_has_focus(base)` and the background ID otherwise.
   `dialog_trigger(base)` gives the pending action's target.
5. Commit data only on `ok(2)`. Dismissal returns `ok(1)` and other accepted
   events return `ok(0)`. Errors 1, 2 and 3 mean denied, miss and invalid
   event respectively. Rejections preserve state.
6. Redraw the background, then call `dialog_paint(base, title, detail, confirm)`
   once per frame. `dialog_tree` takes the same arguments and emits JSON
   or `null` when closed. Pass the same detail used to open or retarget.
   Panel trees report capture, body line range, footer and button bounds.
   Only modals advertise `"modal":true`.

Use nonempty printable ASCII labels without double quotes or backslashes.
Title and Confirm allow 24 and 11 bytes. Panel detail accepts up to 4096
bytes with LF-separated lines of at most 50 characters. For the original
fixed modal, reserve just three cells and use
`dialog_open(base, trigger, outside, allowed)` with one detail line of at
most 56 characters. The fixed modal has no drag handles.

## Reference and limits

The implementation follows Rune d14c951's [dialog builder](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/dialog/builder.rs),
[headless dismissal policy](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/dialog.rs)
and [footer and resize tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/dialog_footer_resize_tests.rs).

Crude uses integer pixels, one left-to-right panel and three fixed buttons.
The two drag handles are enabled together. Size ranges from 352 × 176 to
640 × 480, further limited by space below and to the right of the anchor.
The 16 px margin shrinks on tight surfaces to fit the initial panel.
Rune lets the host choose size limits and retain offsets between opens.
Crude samples the release coordinates even without an intervening move.
The body scrolls in whole 16 px lines with a position indicator. Rune also
supports arbitrary child content, wheel events, RTL grips and cursor changes.

[Oil tests](../tests/dialog.oil) cover all five changes. The optional
[reference check](../tests/dialog-reference.py) compiles Rune's pure movement
helpers in a temporary directory, compares 33 positions across three sizes
and checks gallery JSON and pixels. Run it with a local pinned checkout and
a built gallery. Append the QEMU executable and ARM64 gallery to check both.

```sh
python3 tests/dialog-reference.py out/rune-reference-d14c951 out/gallery
```
