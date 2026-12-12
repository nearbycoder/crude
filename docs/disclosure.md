# Trail guide

Expand a route to see distance, ascent, walking time and an elevation profile.
North ridge starts open. River pass is disabled. Press **M** or tap the mode
button to allow several open routes. Switching back to single keeps the
focused route if open, otherwise the first open route.

```sh
out/gallery tree disclosure down enter at 100
out/gallery png disclosure tap 200 170 at 74 > swap.png
out/gallery tree disclosure m end space at 900
```

Arrows, Tab and Shift+Tab (`back`) wrap across enabled headers. Home and
End reach the first and last enabled header. Moving focus leaves expansion
alone. Enter, Space, `press` and header taps toggle. Escape closes the
focused section. A tap on the body or background misses. Try the
[replay](../tests/disclosure.replay) to switch to Lake loop and then open
Pine grove alongside it.

## Use the model

The [Oil module](../src/disclosure.oil) needs the surface and text helpers.
The [scene](../examples/disclosure.oil) also uses the standard widget colors.
No extra gallery dependencies are required. Reserve disjoint blocks of
`disclosure_slots(capacity)` cells in 41000..48999. A block uses
12 + 7 × capacity cells for 1 through 128 items. The scene uses 41000..41039.
A capacity of one gives a standalone disclosure.

```oil
// Two routes, single expansion, allow both closed, 300 ms spring.
disclosure_init(41000, 2, false, true, 300);
disclosure_layout(41000, 20, 88, 456, 32);
disclosure_add(41000, 34, true, false);
disclosure_add(41000, 50, false, false)
```

- `disclosure_init(base, capacity, multiple, collapsible, duration)` resets
  the clock and the whole block. Duration is 0 through 10000 ms. Zero
  snaps. With collapsible off an empty initial group is legal, but after
  opening an item the last open one cannot be dismissed. Single mode
  still allows replacement. `disclosure_set_multiple(base, multiple)`
  changes mode.
- `disclosure_add(base, height, expanded, disabled)` appends a section
  with a measured body height of 0 through 65535 pixels. The caller owns
  its label and body. Invalid construction, including two initially open
  items in single mode, faults.
- `disclosure_set_disabled(base, i, disabled)` and
  `disclosure_disable_group(base, disabled)` preserve expansion. Disabled
  headers reject direct actions and lose focus. Exclusivity can still
  close a disabled sibling. Focus advances to the next enabled header,
  or 512 if none. Re-enabling a group restores the first enabled header.
- `disclosure_step(base, i, event, allowed)` emits the following requests.
  It leaves trigger focus to the caller. Requests that already match the
  phase and attempts to dismiss the required last item return `ok(0)`.

| Event | Change | Successful result |
|---|---|---|
| `open` or opening `toggle` | Expand | `ok(1)` requests content focus |
| `close`, closing `toggle` or `escape` | Collapse | `ok(2)` requests trigger focus |
| `outside` | Collapse | `ok(0)` leaves focus alone |

Use `disclosure_action(base, i, name, allowed)` for static bodies. It
accepts the events above and the accessible actions `click`, `focus`,
`expand` and `collapse`. Activation focuses the trigger because there
are no interactive children in this adapter. Use the step API when the
host can move focus into a body. Outside dismissal is an explicit event.

`disclosure_key(base, key, allowed)`, `disclosure_focus(base, i, allowed)`
and `disclosure_tap(base, x, y, allowed)` share that trigger model.
Permission denial and disabled targets return `err(1)`, misses and missing
targets return `err(2)`, and unknown keys or events return `err(3)`.
Denial takes precedence and preserves the model. Configuration functions
are for the owning application. Gate any edits triggered by user input.

## Layout, animation and accessibility

`disclosure_layout(base, x, y, width, header_height)` sets the group origin
and uniform header dimensions. Width and header height must be positive.
The first header's right and bottom edges must be at most 65535. Header
hit boxes exclude right and bottom edges. `disclosure_top(base, i)` gives
the current header position or group bottom at the item count.
`disclosure_visible(base, i)` gives the current clipped body height.

Advance `disclosure_tick(base, absolute_ms)` before timed actions. Equal
and earlier times do nothing. The return value reports changed progress.
The critical spring uses the kit's default 300 ms perceptual duration in
the scene. It carries velocity through reversals, samples independently
of frame cadence and snaps at three durations. `disclosure_progress` runs
from 0 to 1000000. Pass it to `disclosure_arrow` for a rotating triangle
with optional RTL mirroring. `disclosure_fill` and `disclosure_text` clip
body-local rectangles and glyphs to the current reveal. Continue drawing
the body until its visible height reaches zero.

Use `disclosure_item_begin(base, i, label, description, accordion)` and
`disclosure_item_end(base, i, accordion)` around the JSON children of
an **open** region. Call both helpers for every item, including closed
ones. Labels and descriptions accept printable ASCII. The semantic tree
tracks expansion immediately, even during visual exit. The standalone
trigger links to its open region through `controls`. The accordion omits
that link and adds a `content-clip` group, following the kit fixtures.
Keys `trigger` and `content` are local to each item.

## Reference and checks

At Rune [d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd),
`crates/rune-headless/src/disclosure.rs` defines phase transitions and
focus effects. The kit containers accept caller-controlled expansion.
Single and multiple selection follow the kit gallery stories. The last-open
rule, mode switching, wrapping arrow navigation and animated body height
are Oil policies. Rune's collapsible animates the triangle. This example
uses a pixel font, fixed measurements and a rectangular clip. It does not
implement arbitrary element trees, system focus, custom trailing controls,
hover, measured text flow or the full Rune spring solver.

[Oil tests](../tests/disclosure.oil) exercise state, permission checks,
motion, clipping, navigation, hit testing and the rendered replay. For an
optional source comparison, set `OIL` to a host compiler and run from the
repository root with Python 3 and rustc supporting edition 2024.

```sh
python3 tests/disclosure-reference.py /path/to/rune
```

The [comparison](../tests/disclosure-reference.py) compiles Rune's pure
machine and checks both phases against all five events. It compares the
shared accordion fields with both kit disclosure JSON fixtures and samples
the Oil motion against a double-precision critical spring at 2001 points.
The numerical check covers a 300 ms duration with two reversals. It
does not compare rendered pixels with Rune.
