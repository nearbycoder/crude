# Color Grade

Adjust the exposure and warmth of a sunset. Type over the selected
exposure, tap a number to place the caret, click a stepper or drag a
label horizontally. The preview follows the last accepted values.

```sh
out/gallery tree numberfield paste "-.125" enter
out/gallery tree numberfield paste "9.2"
out/gallery tree numberfield paste "9.2" tab
out/gallery png numberfield grab 80 210 move 92 210 release 92 210 > grade.png
out/gallery tree numberfield tap 445 292 pagedown
```

Exposure uses quarter stops from −4 to 4 EV. Warmth accepts integers
from −100 to 100 and steps by 5. Up and Down take one step. Page Up
and Page Down move 1 EV or 50 warmth units. Tab and Shift+Tab commit
the draft and select the other number. Enter applies the current draft.
Escape restores the latest accepted value. During a drag it restores the
value captured at the start. Left, Right, Home, End, Shift selection,
Ctrl+A, Backspace and Delete use the [ASCII editor](editor.md).

The label at x = 24 through 161 is the scrub handle for each row.
The rows start at y = 186 and 260 and are 64 pixels high. A click
within three pixels focuses the input. Dragging horizontally more than
three pixels starts a scrub, counting the full distance at four pixels
per step. Crossing the other row keeps the original capture.

## Model

Build [the editor](../src/editor.oil) before
[the number field](../src/numberfield.oil). The model needs 160 exclusive
cells per field in 41000..48999. Keep a separate 21-cell destination for
formatting. The [scene](../examples/numberfield.oil) uses two models at
41000 and 41160 and shares scratch at 41320.

```oil
numberfield_init(41000, 2, "-100", "100", "0.25", "1.5", true, false);
numberfield_options(41000, 4, 4, false, false);
let focus = numberfield_focus(41000, true, true, true);
let edit = numberfield_text(41000, "-1.235", true);
let commit = numberfield_commit(41000, true, true);
```

The editor now shows `-1.24`. Match each input result in application
code. Passing `allowed = false` to an event returns `err(1)` without
mutation. A disabled stepper also returns `err(1)`. A miss or unfocused
key gives `err(2)`, and invalid events, overlapping captures or rejected
editor splices give `err(3)`. Malformed printable drafts are successful
edits that set the invalid flag.

- `numberfield_init(base, scale, low, high, step, initial, fixed, optional)`
  accepts decimal strings with a dot. The bounds and step must fit the
  scale exactly. An inverted range collapses at the minimum. A nonpositive
  step becomes one tick. Fixed mode pads trailing zeros. Optional mode
  allows an empty value. Invalid construction arguments fault.
- `numberfield_options(base, pageSteps, pixelsPerStep, comma, grid)`
  configures a settled, idle field. Defaults are 10 steps, 4 pixels, dot,
  and no step snapping. Zero page steps becomes one and a zero rate
  restores the default. The maximum rate is 1,000,000 pixels. Comma mode
  also accepts dot and formats with a comma. Grid mode requires a whole
  number of steps between bounds. It snaps accepted numbers to the nearest
  step from the minimum, with ties going to the higher value. For example
  the exposure draft `-.125` commits to `0.00`.
- `numberfield_focus(base, active, selectAll, allowed)` commits on blur.
  `numberfield_key(base, key, allowed)` handles the keys above, including
  `space`, `increment`, `decrement` and `press` (Enter).
  `numberfield_text(base, value, allowed)` replaces the selection once.
  `numberfield_commit(base, force, allowed)` returns `ok(0)` for a repeated
  blur and `ok(1)` for a commit. Use force for Enter.
- `numberfield_set(base, value, allowed)` takes an absolute decimal string
  and rejects malformed values. `numberfield_step(base, up, count, allowed)`
  takes a positive count of single steps. Both work without focus.
  `numberfield_limit(base, up)` identifies disabled stepper directions.
- `numberfield_pointer(base, phase, x, y, shift, alt, allowed)` expects a
  caller hit test on `down`. Supply unsigned 32-bit pixel coordinates.
  Each `move` accumulates signed travel. Shift multiplies whole steps by
  ten and Alt slows travel tenfold. Both together use normal speed.
  Hitting a bound clears leftover motion. `up` ends the gesture and
  returns `ok(2)` for a click that requests focus. `cancel` rolls back an
  active scrub. The gallery adapter uses normal speed and samples the
  release coordinate as a final move for one-shot scripted drags.

## Drafts and accessibility

`numberfield_draft(base)` gives 0 for synced, 1 for editing, 2 for an
intermediate prefix, and 3 for invalid. The live buffer at
`numberfield_editor(base)` preserves signs, spaces and trailing zeros.
Use editor accessors and selection functions there. Route text changes
through the number field so validation runs. A valid complete edit updates
the accepted value immediately. A lone sign, or a trailing dot with a
fractional scale, leaves that value alone. Out-of-bounds and excess
precision drafts stay visible and invalid until commit. Commit clamps
and rounds numeric text, accepts a trailing separator after digits, and
reverts malformed or required-empty drafts. Without grid mode, decimal
rounding takes ties away from zero independently of step size.

`numberfield_value(base)` returns the accepted value. Zero means empty.
Numeric zero is encoded as `numberfield_zero()`, with each tick above or
below that origin worth 10 to the power of minus the scale.
`numberfield_effective(base)` is the prospective commit used for stepping,
scrubbing and stepper availability. `numberfield_format(base, value,
scratch, numeric)` writes canonical bytes and returns their count. Numeric
mode uses a dot and trims fractional zeros. `numberfield_properties(base,
scratch)` appends JSON properties to an already started object. The
scene's `spin-button` exposes raw `value`, exact `committedText`, focus,
validation, selection, scrub state, bounds and stepper children. Its
`range` is [accepted, minimum, maximum, step] and is omitted when empty.

## Scope and checks

This implements a bounded subset of Rune's
[FixedDecimalCodec and discrete scrub](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/number_field).
Step-grid snapping is a Crude option. The scale is 0 through 18 and
absolute scaled values must be below 10¹⁸. Oversized digit sequences
clamp on commit. Drafts fit 128 printable ASCII bytes. The pixel font
shows placeholders for unsupported punctuation. JSON readers using binary
floating point may lose precision, so use `committedText` for exact values.
This subset omits unbounded and floating-point modes, Unicode separators,
controlled bindings, event callbacks and passive lost-release detection.

[Standalone checks](../tests/numberfield.oil) cover editing, precision,
capture, denial and replay pixels. The optional
[reference comparison](../tests/numberfield_compare.py) needs Python 3.10+,
Rust with edition 2024 and a local Rune checkout at the revision above.
It compares draft state, accepted text, committed text and one increment
for a required scale-two field with bounds ±100, fixed padding and step
0.25. It compiles the reference decimal implementation in a temporary
directory and does not run the Rune UI.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 python3 tests/numberfield_compare.py ../rune
```
