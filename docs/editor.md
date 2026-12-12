# Single-line editor

[Field Notes](../examples/editor.oil) opens with “North” selected. Type one
printable ASCII byte per key or use `space`. The [replay](../tests/editor.replay)
types “South”, taps the observation field and replaces “4800” with “5200”.

- Use `left`, `right`, `home` and `end` to move. Prefix these with `shift+`
  to extend a selection. Plain Left and Right collapse it to the corresponding
  edge. `up` and `down` jump to the start and end.
- `selectall` or `ctrl+a` selects the line. `backspace` and `delete` remove a
  selection or the previous or next byte, respectively.
- `tap X Y` focuses a field and places the caret. `tab`, `back` and `press`
  switch fields. `escape` blurs. The caret blinks every 500 ms of scene time.

## Pointer selection

Drag in either direction. The pressed field keeps the pointer across rows
until release. Hold a drag at either end of the text area to scroll one
column every 50 ms. During capture the caret stays visible and the tree
reports `dragUnit`. Escape or a script `cancel` restores the prior focus,
selection, viewport and blink timing.

Double-click to select a word, then keep holding to extend by whole words.
Three or more clicks select the field. Successive presses must land within
4 pixels on each axis in the same field, at most 500 ms apart. Dragging,
cancelling, typing or moving by keyboard ends the sequence.

Run these after [building the gallery](gallery.md). In order they select
backwards from 19 to 6, scroll to `firstVisible` 6 with the caret at 40,
restore “North”, select “Baker” and select the entire location.

```sh
out/gallery tree editor grab 272 140 move 180 250 release 116 250
out/gallery tree editor selectall paste 01234567890123456789012345678901234567890123456789 home grab 104 142 move 484 142 at 300 release 484 142
out/gallery tree editor grab 80 250 move 260 250 escape
out/gallery tree editor tap 174 140 at 100 tap 174 140
out/gallery tree editor tap 174 140 at 100 tap 174 140 at 200 tap 174 140
```

## Using the model

Reserve `7 + capacity` non-overlapping cells within 41000–48999 for each
[editor](../src/editor.oil). Call `editor_init(base, capacity, columns, value)`
with positive capacity and 1–167 visible columns. Each field starts unfocused
with the caret at the end. After successful initialization, use these calls.

- `editor_focus(base, focused, allowed)` preserves the selection.
  `editor_key(base, key, allowed)` requires focus.
- `editor_select(base, anchor, caret, allowed)` sets directed byte offsets.
  `editor_replace(base, value, allowed)` replaces the half-open selection or
  inserts at the caret. Pass an empty string to delete the selection.
- `editor_paint(base, left, top, show_caret)` draws a 64-pixel-high field of
  width `editor_width(base)`. The viewport follows the caret.
  `editor_point(base, left, top, x, y, extend, allowed)` rounds to the nearest
  visible boundary and preserves the anchor when `extend` is true.
- For a drag, save the original `editor_hit(base, left, x, clicks == 2)`.
  Pass it and each new hit to `editor_drag_select(base, clicks, origin, hit,
  allowed)` with 1, 2 or 3 clicks. The scene owns capture, timing and rollback
  outside the editor's cells.
- Read `editor_length`, `editor_anchor`, `editor_caret` and `editor_first`
  with the base. Use `editor_byte(base, index)` or `editor_write_value(base)`
  for allocation-free access or quoted JSON output. `editor_value(base)`
  takes an immutable copy and consumes length + 1 bytes of Oil's snapshot arena.

Initialization and input return the caret on success. Errors leave the model
unchanged. Code 1 means permission denied, 2 means a pointer miss or absent
focus, and 3 means invalid input, capacity overflow or invalid configuration.

The [tests](../tests/editor.oil) cover directional selection and replacement
based on Rune's [TextEdit](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/lib.rs)
and [key handling](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/input.rs).
The [Rune click tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/input_click_tests.rs)
inform the click count, character hit and drag reversal rules. Crude uses a
fixed interval and scroll rate. Words group ASCII letters, digits and
underscores. Spaces form separate runs and other punctuation selects one
byte at a time. There is no platform-specific trailing-space selection.
This subset handles one ASCII line with one caret, without IME, clipboard or
undo. Case survives in the model. Crude's pixel font displays uppercase
letters and substitutes boxes for unsupported punctuation.
