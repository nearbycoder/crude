# Anchored popovers

The [trail map](../examples/overlay.oil) shows the preferred placement in
the header and the resolved placement inside the popup. Tap a marker or
use Tab and Back to visit the five waypoints. Arrow keys choose a side.
Page Up and Page Down cycle alignment. Enter or Press toggles the active
marker. Escape, the close button and outside taps dismiss the popup,
returning focus to the marker. Try `tap 55 104 up pagedown` to see the
top-left marker flip both side and alignment.

## API

[overlay.oil](../src/overlay.oil) needs the Crude surface. Reserve 16
consecutive cells per instance within 41000–48999. Use integer pixels.

1. After creating the surface, call `overlay_init(base, x, y, w, h, margin)`
   with the window or a smaller boundary. This resets the popup to closed.
   Repeat after resizing. The inset must leave positive width and height.
2. Call `overlay_place(base, x, y, w, h, popup_w, popup_h, side, align, gap)`
   with a positive trigger rectangle inside the window and positive popup
   dimensions. Repeating placement retains the open state. Sides 0–3 mean
   bottom, top, right and left. Alignments 0–2 mean start, center and end.
   Use margin 8, gap 4, side 0 and alignment 0 for Rune's defaults.
3. Read `overlay_x`, `overlay_y`, `overlay_width`, `overlay_height`,
   `overlay_side`, `overlay_align`, `overlay_shifted` and `overlay_fitted`
   with the base after successful placement. Paint open popups last.
4. `overlay_set_open(base, open, allowed)` and
   `overlay_key(base, key, allowed)` return the resulting open bit.
   The module recognizes `press`, `enter` and `escape`. Query
   `overlay_open(base)` for visibility.
5. Dispatch taps front to back. `overlay_hit(base, x, y)` returns 2
   for popup content, 1 for the trigger, 3 for an outside press while
   open, or 0 for a miss. `overlay_tap(base, x, y, allowed)` returns the
   hit number on success. It consumes content taps, toggles the trigger
   and dismisses on outside presses. Stop dispatch on success. Hit boxes
   exclude the right and bottom edges.

Initialization and placement return `ok(0)`. Errors 1, 2 and 3 indicate
denied input, a miss and invalid configuration or key respectively.

## Scope

[Tests](../tests/overlay.oil) include the
[Rune Kit anchor example](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/popover.rs).
Following [Rune floating placement](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/floating.rs),
a side or start/end alignment flips when the opposite choice fits.
Crude rounds center positions half up, caps oversized dimensions to the
inset boundary, then clamps both axes. A popup may cover its trigger
if neither side fits. The caller paints and fits content, orders layers,
and tracks focus. There is no automatic scrolling or portal tree.
