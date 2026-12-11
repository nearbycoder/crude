# Modal confirmation

[Dialog](../src/dialog.oil) follows Rune's [modal behavior](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/dialog.rs)
and [focus tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/dialog_focus_tests.rs).
A centered 384 × 192 panel dims the background and takes focus on Close.
Tab and Shift+Tab cycle through Close, Cancel and the confirmation button.
Pressing the body preserves focus. Escape, Close, Cancel and an enabled
backdrop dismiss the panel. Every exit restores focus to the trigger.

## Calling the module

1. Reserve three consecutive cells starting at `base` in 41000–48997.
   Call `dialog_init(base, trigger)` with the initial background focus ID.
   Use `dialog_set_trigger(base, id, allowed)` for background navigation.
2. Call `dialog_open(base, id, outside, allowed)` with the trigger that
   opened the panel. Set `outside` to allow backdrop dismissal.
   Supply a surface at least 384 × 192 for the entire interaction.
3. While `dialog_active(base)`, route input exclusively to
   `dialog_key(base, key, allowed)`, `dialog_tap(base, x, y, allowed)` or
   `dialog_action(base, button, allowed)`. A miss still consumes the event.
   `dialog_focus(base)` gives the button index while open (0 Close, 1 Cancel,
   2 Confirm) and the trigger ID when closed. `dialog_trigger(base)` always
   gives the saved ID.
4. Commit application data only on `ok(2)`. Dismissal returns `ok(1)`,
   opening or moving focus returns `ok(0)`. Errors 1, 2 and 3 mean denied,
   miss and invalid event respectively. Rejections preserve state.
5. Redraw the background, then call `dialog_paint(base, title, detail, confirm)`
   once per frame. `dialog_tree` takes the same arguments and writes an
   embeddable JSON object, or `null` when closed. Mark background controls
   inert and unfocused while the dialog is open.

Use nonempty single-line printable ASCII strings of at most 24, 56 and 11
bytes respectively. Double quotes and backslashes are rejected. The pixel
font supports a subset of ASCII. This component handles one modal with
three fixed buttons. It omits stacking, movement, resizing and arbitrary
content.

## Snapshot example

[Snapshots](../examples/dialog.oil) keeps two archive flags in memory.
Use `tab` or `back` to move, `press` or `enter` to activate, and `escape`
to cancel. Tap a row to open its dialog. The [replay](../tests/dialog.replay)
uses `tap 397 246 back` to focus Archive for Glacier. Append `press` to
archive it, then `press back press` to restore it.
[Interaction tests](../tests/dialog.oil) cover denial, focus, hit boundaries,
background isolation, commit, cancellation and rendered pixels.
