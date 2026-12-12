# Harbor Line

[The example](../examples/sheet.oil) starts with the stop list open at
Medium. The map is inert while the sheet owns focus. Once registered in
the gallery, these commands expand the sheet, scroll to the last stop and
pin it, or drag it partway down.

```sh
out/gallery tree sheet press at 180 tab end tap 52 337
out/gallery png sheet grab 248 196 move 248 265 > pull.png
out/gallery tree sheet grab 248 196 at 50 move 248 156 at 60 release 248 156 at 240
```

- Tab and Shift+Tab (`back`) cycle through the grabber, stops, Pin,
  Less motion and Done. Press, Space or Enter activates a button or switch.
- On the grabber, Up expands, Down collapses and activation toggles the
  detent. Drag the pill or title to resize. A click within three pixels
  activates the grabber. The JSON tree lists the available grabber actions.
- Scroll the stops by dragging, or use Up and Down with list focus.
  Page Up, Page Down, Home and End also work from the grabber. Pulling
  down uses up the scroll offset first, then moves the sheet. Escape
  during capture cancels the gesture and restores the previous scroll offset.
- Pin blocks drag dismissal, Escape, the dismiss action and backdrop taps.
  Done closes even when pinned. Closing restores focus to Open Harbor Line.
  Opening again remembers the detent and scroll position.
- Less motion finishes an active transition immediately and disables future
  tweens. Direct manipulation still tracks the pointer.

## Model

[The Oil model](../src/sheet.oil) needs only `surface.oil`. Reserve
`sheet_cells()` consecutive caller-owned cells (34) within 41000..48999.
The example uses 41000..41033 and three separate click-tracking cells.
Initialize each instance with `sheet_init(base, control_count)`, where
`control_count` is positive. Configuration functions are for the host.

| Call after initialization | Meaning |
|---|---|
| `sheet_layout(b, h, safe_top, safe_bottom, keyboard, content, chrome)` | Set viewport height and insets, scrollable content height and combined fixed header and footer height. A layout change ends capture and settles immediately. |
| `sheet_detents(b, mask, medium, large, margin)` | Configure outside capture. Mask 1 enables Medium, 2 Large, and 0 or 3 both. Fractions are whole percentages, default 50 and 92. Default top margin is 12. |
| `sheet_thresholds(b, snap, dismiss, fraction)` | Set velocity thresholds in points per second and downward travel in percent of the lowest stop. Defaults are 350, 600 and 35. |
| `sheet_policy(b, dismissible, outside, reduced)` | Control interactive dismissal, outside taps and reduced motion independently. Defaults are true, true and false. |
| `sheet_presentation(width, breakpoint, desktop)` | Return 0 below the breakpoint, otherwise the desktop mode. Use 640 and 1 for Rune defaults. Codes 0, 1 and 2 denote sheet, dialog and popover. |

Pass a permission boolean last to input functions. Denial always returns
`err(1)` before mutation. The example reports `err(2)` for a miss, including
pointer downs the host should route to tap. Unsupported input or a phase
error yields `err(3)`. Successful payloads encode effects as flags. Zero
means no sheet effect, 1 opened, 2 dismissed, 4 changed detent, 8 snapped,
and 12 changed then snapped. Focus or scroll changes can return zero.

- `sheet_open(b, trigger, allowed)` remembers a numeric return target.
  `sheet_open_at` adds a detent before permission. Use 0 for Medium, 1 for
  Large. `sheet_set_detent` also works before opening. Query `sheet_opened`,
  `sheet_detent`, `sheet_focus` and `sheet_dragging` with the base.
- Use `sheet_tab(b, backwards, allowed)` or `sheet_focus_at(b, index, allowed)`
  with zero-based controls. Route keyboard or accessibility requests through
  `sheet_action(b, action, allowed)` with `press`, `expand`, `collapse` or
  `dismiss`. Use `sheet_dismiss(b, outside, allowed)` for gated dismissal and
  `sheet_close(b, allowed)` for explicit completion.
- Advance `sheet_tick(b, absolute_ms)` before timed events and frames. It
  returns whether to repaint. Call `sheet_grab(b, pointer_y, body, allowed)`,
  then `sheet_drag(b, pointer_y, release, allowed)` for each move and final
  release. Use `sheet_cancel(b, allowed)` to restore the resting detent.
  Pass true for body to let the inner list consume movement before a
  downward handoff. `sheet_scroll(b, offset, allowed)` clamps to
  `sheet_limit(b)`. Query the resulting `sheet_offset(b)`.
- `sheet_stop(b, detent)` gives an enabled height in hundredths of a point.
  `sheet_position(b)` measures the displayed top edge from the viewport
  bottom in the same units, including keyboard lift. `sheet_top(b)` returns
  the rounded, clipped Y coordinate from the top in whole points.
  `sheet_padding(b)` excludes safe area already covered by the keyboard.
  `sheet_scrim(b)` reports logical opacity in thousandths and
  `sheet_backdrop(b)` also accounts for animation.

## Checks and scope

The behavioral reference is Rune
[`sheet.rs`](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/sheet.rs)
and its [tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/sheet_tests.rs).
The [Oil tests](../tests/sheet.oil) include geometry, velocity smoothing,
stale samples, gates, focus, handoff, cancellation, permission and pixels.
Run the optional [comparison](../tests/sheet-compare.sh) with a local
checkout at the linked revision, Rust 2024 support and an Oil host compiler.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 tests/sheet-compare.sh /path/to/rune
```

The sweep compares 8,192 one- and two-move drags on a 390 × 844 viewport
with both starting detents and both dismissal policies. It checks exact
effect flags and final detents, allowing 0.0101 point for displayed position
and 0.00101 for normalized opacity. It does not compare rendered pixels
against Rune.

Oil uses unsigned whole-point input, millisecond time and fixed-point
velocity. Viewport height and keyboard inset are limited to 65,535,
pointer Y saturates there and content height is limited to 4,294,967,295.
Floating-point edge cases and sub-millisecond samples may differ. The
example uses a 180 ms cubic ease-out and immediate cancellation. It
reflows the stop list as the panel grows. Nested scroll handoff and the
map are example choices. Desktop presentation is a policy helper only.
The example provides a Crude accessibility tree without a native bridge,
haptics, a spring solver or a desktop dialog/popover renderer.
