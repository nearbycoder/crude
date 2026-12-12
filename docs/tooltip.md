# Tide Watch

[The scene](../examples/tooltip.oil) pairs a unit switch with a tooltip
and a pier button with an interactive hover card. The chart uses sample data.

- Hover over **Meters** for 600 ms or Tab to it for an immediate hint.
  Press or tap to change units and dismiss the hint.
- Hover over **North Pier** for 300 ms. Cross the gap to the card and tap
  **Save pier**. A second tap removes it. The card stays open while the
  pointer travels between the facing edges. Leaving starts a 200 ms grace period.
- Tab and Shift+Tab cycle the two triggers. Focus alone leaves the pier
  card closed. Enter on the pier simulates a hover for keyboard access.
  Press Enter again with the card visible to save or remove the pier.
  Tapping the pier also starts a hover. Escape or an outside tap dismisses.
- Both surfaces request bottom placement and flip above their triggers.
  The wider pier card also flips from start to end alignment.

```sh
out/gallery tree tooltip tab
out/gallery tree tooltip back enter at 300 enter
out/gallery png tooltip tab press tap 360 292 at 300 tap 354 225 > tide.png
```

The tree includes the tooltip description and link only while mounted.
The pier card appears as a group with a button, including during the grace
period. The scene uses 41000–41060. Send local coordinates to
`tooltip_scene_hover(x, y, inside)` and pass false on exit. It reports
whether to repaint. Keep ticking even when the pointer is stationary.

## Delay model

[tooltip.oil](../src/tooltip.oil) only needs the Crude surface helpers.
Reserve `tooltip_cells()` consecutive cells (28) per hint inside 41000–48999.
The model is independent of the active surface size. Use unsigned integer
milliseconds from one monotonic clock.

| Constructor | Open | Close | Warm interval | Open on focus | Dismiss on press |
|---|---:|---:|---:|---|---|
| `tooltip_tip(b)` | 600 | 0 | 300 | yes | yes |
| `tooltip_card(b)` | 300 | 200 | 0 | no | no |

Both presets accept content hover. For a custom policy use
`tooltip_init(b, show, hide, skip, on_focus, interactive, dismiss_press)`.
Initialization clears previous geometry. `tooltip_reset(b)` clears active
inputs, timers and close history while retaining policy and placement.

Call `tooltip_step(b, event, now, allowed)` for each event. The accepted
names are `trigger-enter`, `trigger-leave`, `content-enter`, `content-leave`,
`focus`, `blur`, `press`, `escape` and `tick`. A wake requests a future tick.
Only ticks expire deadlines. The comparison includes Rune's 1 ms tolerance.

| Code | Successful step effect | `tooltip_phase(b)` |
|---:|---|---|
| 0 | None | Closed |
| 1 | Wake at `tooltip_due(b)` | Opening |
| 2 | Opened | Open |
| 3 | Closed | Closing |

`tooltip_open(b)` includes Closing. The deadline is zero when idle.
A leave during Opening cancels the wake with no close effect. Returning
during Closing cancels the close with no open effect. A natural close
records the event time, available through `tooltip_has_closed` and
`tooltip_last_closed`. Re-entry within a positive warm interval skips the
delay. Explicit dismissal clears that memory and content hover while
preserving trigger hover and focus. Read the inputs with
`tooltip_trigger_hovered`, `tooltip_content_hovered` and `tooltip_focused`.
Denied steps and pointer samples return `err(1)` without mutation. Unknown
events and invalid placement arguments return `err(3)`.

## Placement and pointer input

1. Set `tooltip_boundary(b, x, y, w, h, margin)` for the window or an inset
   pane. The margin must leave positive dimensions. Repeat placement after
   changing the boundary.
2. Call `tooltip_place(b, x, y, w, h, popup_w, popup_h, side, align, gap, mode)`
   with the trigger rectangle and desired size. Both calls return `ok(0)`
   on success and retain the current phase. Use positive sizes, unsigned
   coordinates, and edges, dimensions and gaps up to 65535.
3. Sides 0–3 are bottom, top, right and left. Alignments 0–2 are start,
   center and end. Combine mode bits 1 for side flip, 2 for alignment flip
   and 4 for fit. Start with margin 8, side 0, alignment 1, gap 4 and mode 7.
4. Read `tooltip_x`, `tooltip_y`, `tooltip_width`, `tooltip_height`,
   `tooltip_side`, `tooltip_align` and `tooltip_flags` with the base.
   Outcome bits 1, 2, 4 and 8 mean flipped side, flipped alignment, shifted
   and reduced size. Paint visible surfaces last.
5. Use `tooltip_pointer(b, x, y, inside, now, allowed)` instead of manually
   generating enter/leave events. It returns the same effects as a step.
   Pass false for `inside` on window exit. `tooltip_hit(b, x, y)` gives 0 for
   a miss, 1 for the trigger, 2 for interactive content and 3 for the
   connecting corridor. Rectangles exclude the right and bottom edges.

The corridor extends an existing hover across the gap in either direction.
Its edges interpolate between the two resolved rectangles. It counts as
content hover and can sustain a slow crossing. This is a Crude pointer
policy. Rune's headless delay machine supplies the separate timed grace
period, which can be used alone through direct steps.

## Reference and limits

[Oil tests](../tests/tooltip.oil) cover the
[Rune state sequences](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/tooltip_tests.rs),
geometry, motion, denial and rendering. For a differential check, set
`OIL` to a host compiler and run the following from the Crude root with
Python 3.10+, rustc supporting edition 2024 and a trusted Rune checkout at
`d14c95174d9eaa414724c7c3fc16035a522790fd`.

```sh
python3 tests/tooltip_reference.py /path/to/rune
```

[The optional check](../tests/tooltip_reference.py) compiles extracted Rust
methods in a temporary directory with small stand-ins for the surrounding
types and setters. It compares effects, phases, deadlines and last-close
times for 600 generated events per preset, plus origins, side, alignment
and flags for 1,200 rounded placements across modes 0–3.

Placement always shifts and rounds half up. Without fit it follows
[FloatingPlacement.compute](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/floating.rs),
which allows overflow at the far primary edge if neither side fits.
Fit uses the larger available side when flipping is enabled and neither
fits. It caps the cross dimension and reserves one pixel when shrinking
on the primary axis. Skip painting a zero-size result. Fit, live Rune
layout, fractional inputs, negative gaps and runtime accessibility
callbacks are outside the differential check. The caller owns sizing,
layer order, focus routing and accessible labels.
