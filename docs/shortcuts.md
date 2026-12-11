# Keyboard shortcuts

[The registry](../src/shortcuts.oil) resolves a named chord to an action ID.
The application performs the action only on success. It needs
[surface.oil](../src/surface.oil) for arithmetic and cell access.

- Reserve `2 + 4 * capacity` consecutive unused cells. Call
  `shortcuts_init(base, capacity)` to create or reset a registry. It returns
  false for a capacity outside 1–1024 or an interval outside Oil's workspace.
- `shortcuts_register(base, id, context, name)` adds an enabled binding.
  IDs are unique integers from 1 to 4294967295. A chord has one owner per
  context. `shortcuts_owner(base, context, name)` returns that ID, including
  disabled owners, or zero on a miss. It searches only the given context.
- `shortcuts_match(base, context, name, allowed)` checks permission first.
  It matches all modifiers exactly. A local registration takes priority over
  context 0 (app-wide), including when disabled. A missing local registration
  falls back to context 0. Matching leaves the registry unchanged.
- `shortcuts_enable(base, id, enabled)`, `shortcuts_rebind(base, id, name)`
  and `shortcuts_unregister(base, id)` change existing bindings. Rebinding
  preserves context and enabled state. A failed edit leaves the old chord usable.

Registration, edits and matching return `ok(id)`. Error codes are 1 for denied
or disabled, 2 for no match or unknown ID, 3 for invalid input, 4 for conflict
and 5 for full capacity.

## Chords

`shortcuts_parse(name)` returns a normalized integer or zero for invalid input.
Use up to 63 ASCII bytes with modifiers before one key, separated by `+`.
Case, outer whitespace on each token and modifier order are ignored.
Repeated modifiers are rejected. The low four bits are Ctrl, Alt, Shift and
Super. Linux `mod` or `primary` resolves to Ctrl, `option` to Alt and `cmd`
to Super. For example, `Shift+Mod+KeyK` matches `ctrl+shift+k`.

Keys include letters, digits, F1–F24, navigation, editing, Print Screen and
US punctuation. Use `plus` for the equal key. For context 0 the registry
applies `shortcuts_require_modifier(chord)`. Except for function keys and
Print Screen, at least one of Ctrl, Alt or Super is required. Local contexts
also accept bare keys.

Parsing and the app-wide modifier rule follow Rune's pinned
[accelerator parser](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/shortcuts/parse.rs)
and [registration rules](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/shortcuts/README.md).
Context priority and lock behavior are local to Crude. The registry handles
individual named presses within the process. It does not install desktop
grabs, track releases, suppress repeats or resolve keyboard layouts.

## Mixer demo

In [the scene](../examples/shortcuts.oil), tap a waveform or choose Voice or
Drums with `ctrl+1` and `ctrl+2` (also `left` and `right`). Cycle with `tab`,
`back` or `ctrl+tab`. Tap a command or use its chord.

| Command | Replay chord | Plain key |
|---|---|---|
| Mute selected track | `ctrl+m` | `press` |
| Boost selected track | `ctrl+shift+b` | `up` |
| Lock or unlock both tracks | `alt+l` | `down` |

Locking keeps track selection available. Waveforms illustrate the mix and
produce no audio. The [replay](../tests/shortcuts.replay) boosts Drums and
mutes Voice. The plain keys work with the window driver's limited key set.
