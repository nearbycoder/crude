# Signed and fractional sliders

The [Pitch Lab scene](../examples/precision.oil) uses the same keyboard,
pointer capture and painting code as Playback. Signed values use Oil's
[fixed-point library](https://github.com/nearbycoder/oil/tree/c9153316ec34998f0dcc152eedad261ecce1122e/bootstrap/lib/fixed)
with six places of precision. The monitor visualizes gain, tuning and
stereo position. The demo produces no audio.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery tree precision set -4.4
out/gallery tree precision tab tab set -0.000001 right
out/gallery png precision grab 248 144 move 298 190 release 348 240 > out/mix.png
out/gallery --scene precision --script - --at 0.2 --tree - <<'JSON'
[{"type":"drag","x":248,"y":144,"dx":100,"dur":0.4}]
JSON
```

Gain runs from −24 to 12 in steps of 0.125. The first command snaps
−4.4 to −4.375. Tuning uses quarter-semitone stops. Pan has a pointer
resolution of one millionth and a keyboard increment of 0.02. Use Tab
and Shift+Tab to move between sliders. The virtual drag above reaches −2
halfway through. Escape restores the value from the start of a grab.

## API

Include `bootstrap/lib/fixed/fixed.oil` and `bootstrap/lib/fixed/decimal.oil`
from the sibling Oil checkout before [precision.oil](../src/precision.oil).
The gallery build and tests do this automatically. Set `OIL_HOME` to the
root of an alternate Oil checkout. Both helpers are compiled into the
executable. They add no runtime dependencies.

- After setting up a column, call
  `precision_slider(label, minimum, maximum, step, initial)` with decimal
  strings. Supply increasing bounds within −1,000,000 to 1,000,000,
  a nonnegative step and values with at most six fractional digits.
  Positive steps must divide the span. The constructor clamps and snaps
  the initial value. Ties round toward the greater number.
- A step of zero enables the full fixed-point resolution. Arrow keys
  then move by one percent of the span rounded to the nearest millionth,
  with a minimum of one millionth. Page keys move ten increments.
- `precision_set(i, text, allowed)` targets a row without moving focus.
  Invalid text, an incompatible row, a denied request or an active grab
  leaves the value unchanged. Use `slider_key`, `slider_pointer` and
  `slider_cancel` for other input. Single-value rows support RTL, disabled
  and mixed states.
- `precision_paint(i, scratch)` draws the decimal label.
  `precision_node(i, scratch)` emits a JSON slider object with bounds,
  focus, disabled state, pointer step and
  `range: [value, minimum, maximum, keyboardStep]`. The value is null
  when mixed. Reserve 14 disjoint scratch cells for formatting. The
  integer column printers expose internal biased coordinates, so use
  these helpers for decimal rows.

The [tests](../tests/precision.oil) check midpoint ties, signed zero
crossings, the full representable span at every track pixel, clamping,
RTL, cancellation, denied changes and the painted knob. Fractional
two-handle ranges and binary floating-point inputs remain open.
