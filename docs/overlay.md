# Anchored popovers

The [trail map](../examples/overlay.oil) shows the preferred placement in
the header and the resolved placement inside the popup. Tap a marker or
use Tab and Back to visit the five waypoints. Arrow keys choose a side.
Page Up and Page Down cycle alignment. Enter or Press activates the
focused button. Escape dismisses one layer at a time. Try
`tap 55 104 up pagedown` to flip both side and alignment.

## Try it

Run [the gallery](gallery.md) with these sequences. Each starts fresh.

```sh
out/gallery tree overlay tap 248 194 e up
out/gallery tree overlay tap 248 194 right g o o o
out/gallery tree overlay c tap 122 152
out/gallery tree overlay tap 405 188 escape
out/gallery tree overlay tap 55 104 pageup o a
```

- **E** requests a 180 px elevation card. Above Twin Lakes it fits in
  92 px. Press Right to see the full profile. The compact height is 86 px.
- **G** cycles the gutter in 4 px steps from 0 through 12. **O** cycles
  the cross-axis offset through 0, +24, +48, −48 and −24 px.
- **C** lets an outside tap both close the card and mark the map in mint.
  With Pass off, the same tap only closes the card. Tapping another
  visible waypoint always switches directly to it.
- **D** or Data opens a child dialog. Done, Escape or an outside tap
  closes it and returns focus to Data. Another Escape focuses the marker.
  Changing markers clears the child. Its outside taps never pass through.
- **A** cycles the arrow height through 6, 10 and 0 px. The last example
  clamps the arrow center to x = 84 to clear the rounded corner.

The five footer buttons also work by tap and reopen a closed card.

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

## Placement and dismissal options

- `overlay_place_fit` takes the same arguments as `overlay_place` followed
  by `offset` (0–65535) and `negative` (boolean). Positive offsets go
  right for top/bottom placements and down for left/right. The trigger
  stays fixed. When neither side fits, use the larger space, preferring
  the requested side on a tie. As in [Rune's fit tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/anchor_fit_tests.rs),
  shrinking reserves one pixel when possible. Zero room returns error 3
  and leaves the last placement intact.
- Add arrow height to the gutter for the placement gap. After placement,
  `overlay_arrow_size(base, radius, size)` gives the drawable half-width
  (zero hides it). `overlay_arrow_center(base, radius, size)` gives the
  absolute x or y along the facing edge. The arrow is decorative.
- `overlay_dispatch(base, x, y, through, allowed)` follows `overlay_tap`.
  With `through` enabled, an outside dismissal returns `ok(0)` so the
  caller can deliver the same tap to the underlying target.
- `overlay_dismiss(parent, child, all, allowed)` closes the top open
  layer, or both child-first when `all` is true. It returns the remaining
  depth. Use an open parent and a separate initialized child.

## Scope

[Tests](../tests/overlay.oil) include the
[Rune Kit anchor example](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/popover.rs).
Following [Rune floating placement](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/floating.rs),
a side or start/end alignment flips when the opposite choice fits.
Crude rounds center positions half up, caps oversized dimensions to the
inset boundary, then clamps both axes. Plain `overlay_place` can still cover the trigger.
The [Rune popover](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/popover_widget.rs)
inspired the arrow and outside dismissal. Here forwarding applies to taps
within one scene. The caller orders layers, tracks focus and fits content.
The demo hides the profile below 122 px. There is no automatic scrolling
or portal tree.
