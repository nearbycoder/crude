# Buttons

The [dice tray](../examples/button.oil) starts with five dice. `ROLL` changes
their faces, `- DIE` removes the last die, `+ DIE` adds one and `CLEAR` empties
the tray. Unavailable actions drop out of traversal. A fixed seed makes
`tap 305 280 back back press` and `tab press back back press` produce the
same four faces and total of 16.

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
availability and transient held state.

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
  or disabling the button cancels the press. An idle `move` updates hover.
- `button_disabled(base, index, disabled, focusable)` can keep a disabled
  button focusable while blocking activation. Otherwise focus advances
  when the current button becomes disabled.

This follows [Rune's headless button](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/controls.rs)
including its Enter default. [Rune Kit](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/controls/actions.rs)
defaults Enter off. Crude implements [four variant names](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/controls/actions/skin.rs)
in its own palette, with one pointer per group and rectangular hits.
The demo driver supplies taps and keys. [Tests](../tests/button.oil)
also exercise separate pointer phases. Icon slots, toggle semantics,
animated labels and native accessibility integration are outside this subset.
