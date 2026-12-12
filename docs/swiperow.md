# Postcards

Drag a card right to reveal Star or left to reveal Save and Delete.
Release past the full-swipe threshold to toggle Star or Save. The footer
names the action while it is armed. Drag back to disarm, or press Escape
to cancel. The three dots open both sets of actions without a drag.

```sh
out/gallery tree swiperow right tap 58 104 down left
out/gallery png swiperow grab 380 104 move 72 104 > armed.png
out/gallery tree swiperow grab 380 104 release 72 104
out/gallery tree swiperow left tab enter tab enter
```

- Up and Down move between cards. Right reveals Star and Left reveals
  Save and Delete. Tab and Back cycle between the trailing actions.
- Enter, Space or Press activates the focused action. On a closed card
  it opens an inline menu. Use arrows, Tab or Back to choose an action.
  The scene also accepts `shift+f10` and `contextmenu` as key names.
- Delete asks for confirmation. Cancel has initial focus and occupies
  the original Delete target. Tab then Enter confirms. A trashed card
  retains its place and offers Undo. Escape dismisses a menu, prompt or tray.
- A press on card content captures the pointer. The first movement of at
  least six pixels in either direction locks the axis. A vertical movement
  or tie suppresses the swipe. A click on content focuses the card and
  closes its tray. Buttons and the dots use the ordinary tap route.

The [example](../examples/swiperow.oil) emits a list with stable row,
content and action keys. Each row reports a signed offset, side, open,
dragging, armed, menu, confirmation and card states. Only visible buttons
have hit bounds. The Oil entry point `swiperow_scene_action(row, id, allowed)`
takes zero-based row numbers and the custom action IDs in the tree
(1 Star, 2 Save, 3 request deletion). Confirmation stays a distinct
button. These are local demo edits and reset on the next visit.

## Model

[swiperow.oil](../src/swiperow.oil) uses only the surface helpers.
Reserve `swiperow_slots()` consecutive cells (34) in 41000..48999 per
list, then call `swiperow_init(b)` with the first cell. No row array or
per-frame allocation is needed. Row IDs are 0..65534. `swiperow_none()`
is 65535. Sides are 1 leading and 2 trailing, with 0 for neither.

- `swiperow_start(b, id, x, ms, rtl, width, leading, trailing, full_mask, allowed)`
  starts a horizontal gesture. Supply the physical press coordinate,
  absolute milliseconds, reading direction, row width and action counts.
  Use mask value 1 for leading and 2 for trailing (3 enables
  both). Clear a side's flag if its first action is disabled or unsafe
  for a full swipe. Starting on an open row preserves its starting offset.
  Starting on another closes the previous row.
- `swiperow_drag(b, id, x, ms, release, allowed)` samples the current
  physical coordinate. Times must be nondecreasing within a gesture.
  The final sample can arm and commit in one step. A nonzero success
  value is the committed side. Dispatch its first action once.
  `swiperow_cancel(b, id, allowed)` disarms and restores that row's
  starting state. A previously displaced row stays closed.
- `swiperow_open(b, id, side, width, allowed)` sets a tray width directly.
  Width zero closes just that row. `swiperow_close(b, id, allowed)`
  accepts the sentinel to close any active swipe.
- `swiperow_menu(b, id, x, y, allowed)` closes the active swipe and
  records a menu anchor. The sentinel dismisses the menu. A drag also
  dismisses it. Read `swiperow_menu_row(b)` before using
  `swiperow_menu_x(b)` and `swiperow_menu_y(b)`.
- `swiperow_phase(b)` is 0 closed, 1 dragging or 2 open. Read
  `swiperow_row(b)` and `swiperow_armed(b)` for the active ID and latch.
  `swiperow_offset(b, id, false)` returns a logical offset biased by
  `swiperow_zero()`. Use `swiperow_side(offset)` and
  `distance(offset, swiperow_zero())` for sign and magnitude.
  Pass true for a mirrored physical offset in RTL.

Events return `ok(0)` unless a release commits. Permission denial returns
`err(1)`, scene misses return `err(2)` and invalid transitions return
`err(3)`. Rejections preserve the previous effect list. On success, read
`swiperow_effects(b)` records in order before sending another event.
`swiperow_effect(b, index)` returns the first of three cells containing
kind, row ID and side. Kinds are 1 opened, 2 closed, 3 armed, 4 disarmed,
5 committed, 6 menu opened, 7 menu closed. A committed effect and the
release result describe the same action.

## Thresholds and limits

`swiperow_config(b, 76, 45, 62, 6, 300, 48)` restores the defaults.
The arguments after the base are action width, reveal percentage of tray
width, full-swipe percentage of row width, hysteresis percentage of row
width, flick speed in pixels per second and rubber-band limit in pixels.
Configure between gestures. Widths and pointer coordinates use whole
pixels up to 65535. Coordinates saturate. The row bounds are fixed at
drag start. Velocity uses a 65% new sample weight and a 120 ms freshness
window. The full-swipe threshold clears the tray by 24 pixels where
possible and caps at 90% of the row. For these 456-pixel cards, a slow
release opens at 35 or 69 pixels, arms at 283 and disarms below 256.

This implements the [Rune headless swipe machine](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/swipe_row.rs)
with integer geometry, whole percentages and millisecond input. Fractional
rubber-band displacement rounds down. Near numeric boundaries the floating
point implementation can differ. The scene uses LTR, immediate settling,
a single gallery pointer including mouse, and an inline action menu.
There is no platform haptic, native accessibility bridge, secondary-click
handler, scroll transfer or animated settling. The armed effect can drive
host feedback.

[Focused tests](../tests/swiperow.oil) cover the seven upstream test
scenarios, direction changes, denial, confirmation, pixels and replay.
The optional comparison below needs rustc with Rust 2024 support. It
compiles the local Rune machine and swipe modules in a temporary directory.
Use a checkout at `d14c95174d9eaa414724c7c3fc16035a522790fd`.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 tests/swiperow-reference.sh /path/to/rune
```

It compares phase, logical offset, latch and ordered effect triples on
move and release for 0..480 pixels, both physical and reading directions,
widths 360 and 456, one or three leading actions, two trailing actions and
two timing profiles. This covers 30,784 samples with default thresholds.
