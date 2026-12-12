# Loop Cut

Trim a synthetic eight-beat waveform with two independently focusable
thumbs. The start and end positions run from −4 to 4 beats in eighths,
with at least half a beat between them. The highlighted section follows
the live values. The scene has no audio output.

```sh
out/gallery tree rangepair tap 398 154 left tab right
out/gallery png rangepair grab 123 218 move 198 100 release 210 100 > loop.png
out/gallery tree rangepair r tab right
out/gallery tree rangepair l
```

- Tap or drag across the waveform or rail. A press near a knob preserves
  the grab offset. A track press jumps the nearer thumb. Escape restores
  both the starting value and the previous focus.
- Tab and Shift+Tab switch thumbs. Left and Right move the focused thumb
  visually. Up and Down increase and decrease its value. Page Up and
  Page Down move ten steps. Home and End go to the active limits.
- R mirrors the timeline and horizontal keys. L locks or unlocks both
  thumbs. The CLI uses lowercase `r` and `l`.
- The first command sets the end to 3, steps it down to 2.875, switches
  to the start and raises it to −2.375.

## Using the model

Compile [rangepair.oil](../src/rangepair.oil) after the gallery base
sources through `slider.oil` and Oil's `bootstrap/lib/fixed/fixed.oil`
and `bootstrap/lib/fixed/decimal.oil`. No scene, window or surface setup
is needed for model operations. Reserve 20 consecutive caller-owned
cells starting at `b` and 14 separate cells for decimal output.

```oil
rangepair_init(b, "-2.5", "2", "-4", "4", "0.125", "0.5");
rangepair_rail(b, 38, 85, 420, 156, 20);
rangepair_mode(b, false, false);
let change = rangepair_action(b, 1, "set", "2.93", true);
```

`rangepair_init(b, low, high, min, max, step, gap)` takes decimal strings.
Values use Oil's fixed encoding, biased by 10¹² with six decimal places
and a domain of −1,000,000 through 1,000,000. Invalid or out-of-domain
bounds reset the pair of bounds to 0 and 1. Reversed bounds collapse at
the supplied minimum. Invalid initial values default to the respective
outer limits. The strings `-inf`, `inf` and `+inf` clamp initial values to
the corresponding end. A nonpositive or invalid gap becomes zero and a
positive gap is capped at the span. A short interval expands upward first,
then backs the start down if needed. Initial values can be off the grid.

A positive step anchors the grid at the global minimum. Input clamps to
the partner's limit before snapping, with exact ties going higher. If
the closest stop crosses a limit, the model tries the adjacent stop
inside the interval. The outer Home and End commands always reach the
actual endpoints, even for partial final steps. A nonpositive or invalid
step enables continuous input at one-millionth resolution. Its keyboard
increment is one twentieth of the span rounded to the nearest millionth,
at least one millionth for a positive span.

- Handles 0 and 1 mean low and high. `rangepair_value(b, h)`,
  `rangepair_min(b, h)` and `rangepair_max(b, h)` return fixed coordinates.
  `rangepair_fraction(b, h)` returns a fixed fraction, zero for a collapsed
  range. `rangepair_from_fraction(b, h, f)` clamps a fixed fraction and
  returns the snapped value without editing.
- `rangepair_rail(b, x, y, w, h, knob)` sets integer hit geometry before
  input. The default rectangle is 200 × 24 at the origin. Width and height
  must be positive and at most 2048 and 2016. The diameter defaults to zero
  and is capped at the width. `rangepair_x(b, h)` returns a pixel center.
  `rangepair_split(b)` gives the first pixel of the right half. The two
  hit rectangles meet halfway between the unrounded centers.
- Call `rangepair_mode(b, rtl, disabled)` or replace geometry while idle.
  `rangepair_focus(b)` and `rangepair_capture(b)` return the handle or 2
  for none. Disabled controls expose their ranges and reject input.
- `rangepair_pointer(b, phase, x, y, allowed)` accepts `down`, `move`,
  `up`, `cancel` and `tap`. Down captures one side until release or cancel,
  even outside the rail. A grab within the radius plus two pixels uses
  the original subpixel center and total displacement. Release also
  snaps an initially off-grid thumb. A tap combines down and up.
- `rangepair_key(b, key, allowed)` routes keyboard events to focus.
  `rangepair_action(b, h, action, value, allowed)` accepts `increment`,
  `decrement`, `set` with a decimal string, and arrow, page and limit
  names. It leaves focus intact. Decimal set is a model API.
- Input returns `ok(handle)` or an error. Denial (1), a miss or disabled
  target (2), and invalid input or gesture order (3) leave state intact.
- `rangepair_dump(b, key, label, low_name, high_name, suffix, scratch)`
  writes a group with two slider nodes keyed `key-low` and `key-high`.
  Use printable ASCII for strings. Each node reports its hit bounds,
  states, drag status, formatted value and numeric
  `[value, activeMin, activeMax, keyboardStep]`. A zero increment is null.
  [The example](../examples/rangepair.oil) supplies the final newline.

## Reference and limits

[RangeSliderSpec](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/slider/range.rs)
and the [headless tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/slider/tests.rs)
guide the normalization, controls and accessibility behavior. The midpoint
split follows Rune Kit. This pair supports disabled state. Rune's mixed
state belongs to its single-value slider. The host reads live values and
capture directly. The model provides no Rust callbacks, OS accessibility
bridge, scaling transforms or resizing during capture.

[Oil tests](../tests/rangepair.oil) cover the model, permission failures,
capture, cancellation, replay and painted pixels. For an optional independent
numerical check, use the [locked compiler](../README.md#build) from the
repository root with Python 3, rustc and a local Rune checkout at d14c951.

```sh
OIL="$PWD/oil" OIL_HOME="$PWD/out/toolchain" python3 tests/rangepair_reference.py /path/to/rune
```

The script compiles the pure Rust spec in a temporary directory and
compares 94 results per configuration across 307 deterministic cases.
It uses binary fractions for the finite samples. Decimal rounding,
very small spans and values near floating-point ties can differ from
Rune's f32 and f64 calculations. This check covers the arithmetic only.
