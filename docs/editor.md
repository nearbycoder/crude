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
This subset handles one ASCII line with one caret, without IME, clipboard or
undo. Case survives in the model. Crude's pixel font displays uppercase
letters and substitutes boxes for unsupported punctuation.
