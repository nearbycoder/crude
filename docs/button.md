# Buttons

The [dice tray](../examples/button.oil) starts with five dice. `ROLL` changes
their faces, `- DIE` removes the last die, `+ DIE` adds one and `CLEAR` empties
the tray. Empty and full tray limits remove unavailable actions from
traversal. A fixed seed makes
`tap 305 280 back back press` and `tab press back back press` produce the
same four faces and total of 16.

## Replay the interactions

Build with `tools/build-gallery.sh out/gallery`. Times are absolute milliseconds.
Replace `tree` with `png` and redirect to a file to see the same frame.

```sh
out/gallery tree button move 72 280 pointer-leave move 300 280
out/gallery tree button grab 72 280 move 96 280 move 72 280
out/gallery tree button at 100 grab 420 280 at 900 release 420 280
out/gallery tree button grab 300 280 at 400 at 700 release 300 280
out/gallery tree button grab 72 280 release 72 280 at 599
```

1. Hover moves to `- DIE` without moving keyboard focus. The footer shows a hint.
2. Moving more than eight pixels along either axis cancels a `ROLL` or
   `CLEAR` press, even inside the button. The tree shows `captured` and
   `cancelled` together until release. Returning cannot re-arm this press.
3. Hold `CLEAR` for 800 ms to empty the tray once. Stop at 500 for the
   half-filled bar, or release at 899 to keep all five dice. A tap only
   focuses this button. Keyboard and addressed activation remain immediate.
4. Hold either die control to repeat after 400 ms and every 150 ms after
   that. The example removes three dice, leaving 5 and 3. A short click
   acts once. Leaving pauses repeat and returning resumes it.
5. `ROLL` changes the dice immediately. During the next 600 ms it shows
   three dots and reports `busy` and `disabled` while remaining focusable.
   Duplicate activation is blocked. Use `at 600` to see it ready again.
   Emptying the tray also ends the busy period.

## Using a group

After creating the surface, reserve `button_slots(capacity)` consecutive
cells within 41000–48999 for each independent group of 1–64 buttons.
[The module](../src/button.oil) checks bounds. Keep groups disjoint.

```oil
button_init(41000, 2);
button_add(41000, "SAVE", "contrast", 24, 80, 100, 48);
button_add(41000, "DELETE", "danger", 136, 80, 112, 48);
button_disabled(41000, 1, true, false)
```

The other variants are `neutral` and `outline`. Labels accept 1–40 bytes
from the pixel font, including lowercase letters rendered as uppercase.
Provide at least 36 pixels of height and 20 plus 12 pixels per character
of width. Repaint the background before `button_paint(base)`.
`button_dump(base)` writes a JSON array with bounds, labels, focus,
availability, hover, capture, cancellation, timing and transient held state.

- Pass events to `button_key(base, key, allowed)` or
  `button_pointer(base, phase, x, y, allowed)`. Dispatch an application
  action only for `ok(index)` below 512. `ok(512)` means no activation.
  Errors cover denied or disabled (1), missing target (2), and invalid
  input or conflicting capture (3).
- `tab` and `back` cycle focus. `press`, `space` and `enter` activate.
  `button_press_on_return(base, index, false)` turns off Enter.
  `button_focus(base, index, allowed)` moves focus directly.
  `button_action(base, index, allowed)` activates without moving focus.
- Use `tap` for a click or send `grab`, `move`, `release`. The original
  button stays captured. Returning inside restores its pressed visual.
  Releasing outside, sending `cancel`, pressing `escape` during capture,
  or disabling the button ends the press. An idle `move` updates hover.
  `button_hover(base, x, y, inside)` returns whether to repaint. Pass
  `false` on exit. `button_drag_limit(base, index, pixels)` enables
  cancellation on excess travel. Zero restores ordinary re-entry.
- `button_disabled(base, index, disabled, focusable)` can keep a disabled
  button focusable while blocking activation. Otherwise focus advances
  when the current button becomes disabled. `button_busy(base, index, busy)`
  blocks activation independently and preserves the configured focus policy.

Configure `button_timing(base, index, delay, interval)` before capture.
Use `0, 0` for clicks, a positive delay with zero interval for a one-shot
hold, or two positive values for repeat. Both times are in milliseconds,
up to one day. Leaving before a one-shot fires resets its progress.

Pass elapsed **deltas** to `button_advance(base, delta, allowed)`. Its
`ok(count)` gives the number of actions due for `button_capture_index(base)`.
Apply at most that many while the button stays pressed. A late frame can
cross multiple deadlines. Release never adds a click after a timed action.
See the [scene clock](../examples/button.oil) and [tests](../tests/button.oil).

## Scope

This follows [Rune's headless button](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/controls.rs)
including its Enter default. [Rune Kit](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/controls/actions.rs)
defaults Enter off. Crude implements [four variant names](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/controls/actions/skin.rs)
in its own palette, with one pointer per group and rectangular hits.
Crude uses its own hold, repeat and busy timings. Its drag limit applies
the [cancel-on-drag behavior](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/tests/integration/link_drag.rs)
to selected buttons with one threshold for all pointer types. Busy state
is exposed in the JSON tree. Native accessibility integration, toggle
semantics, icon slots and animated labels are outside this subset.
