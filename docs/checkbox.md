# Checkboxes

In the [transit map](../examples/checkbox.oil), use `tab` and `back` to
cycle through enabled rows. Activate with `space`, `press` or a tap anywhere
in the row. Try `press tap 102 246` to show parks and hide stops.
The locked base map stays visible. The counter shows fully checked layers
out of all editable layers. Mixed layers show part of their map features.

## Try the group

After [building the gallery](gallery.md), run each command from a fresh scene.

```sh
# Toggle all editable layers twice while keeping focus on Parks.
out/gallery tree checkbox tab ctrl+a ctrl+a
# Clear, select Parks through Stops, then shrink back to Lines.
out/gallery tree checkbox ctrl+a ctrl+a tab press shift+down shift+down shift+up
# Paint off from Stops to Parks, revisit Lines and release.
out/gallery tree checkbox grab 80 246 move 80 150 move 80 198 release 80 198
# Preview a stroke and cancel to restore mixed Parks and its focus.
out/gallery tree checkbox tab m grab 80 150 move 80 246 escape
# Lock mixed Parks, clear the remaining layers and unlock Parks.
out/gallery tree checkbox tab m l ctrl+a u
```

Use **Ctrl+Shift+Up/Down** in the window or web demo. These hosts forward
Shift-only arrows as plain arrows for this scene. Replay also accepts
`shift+up` and `shift+down`. Plain arrows cycle focus like Back and Tab.
`m` toggles the focused layer's mixed mark, `l` locks it and `u` unlocks
all three overlays. Unlock works even if nothing can take focus.

## Using the control

After creating a surface, call [`checkbox_init(base, capacity, select_all)`](../src/checkbox.oil).
Reserve `4 + 72 * capacity` consecutive cells within 41000–48999 for each
group. Use a positive capacity including the parent if present. Reinitializing
the group clears its rows and focus. Append rows in tab order with
`checkbox_add(base, label, x, y, w, h, checked, disabled)`. A row needs
at least 36 pixels of height and `60 + 12 * len(label)` pixels of width.
Labels must contain 1–64 printable ASCII bytes and a non-space character.
Quotes and backslashes are rejected. Use the Crude font's supported characters
for visible labels.

- `checkbox_state(base, i)` returns 0 for unchecked, 1 for checked or 2 for
  mixed. `checkbox_indeterminate(base, i, mixed)` masks or reveals the checked
  value. `checkbox_set(base, i, checked)` replaces it and clears mixed.
  These setters configure ordinary rows, including disabled rows.
- With `select_all` enabled, row zero derives its value from enabled children
  and ignores its initial checked flag. It is disabled and unchecked when no
  children are enabled. Activating a mixed row checks it. Bulk actions
  leave disabled rows untouched.
- `checkbox_disabled(base, i, disabled)` updates availability and moves focus
  if necessary. `checkbox_focus(base)` returns 512 when nothing can take focus.
- `checkbox_group_toggle(base, allowed)` (`ctrl+a`) checks every enabled child
  unless all are checked, in which case it clears them. It preserves focus,
  works without a parent and respects an explicitly disabled parent.
- `checkbox_range(base, target, allowed)` applies the last toggled child's
  value through the target, skipping locks. A teal bar marks the anchor.
  Without an anchor the first range toggles the focused child or, from the
  parent, the target. Shift+arrows extend without wrapping. Shift+Space
  (Ctrl+Shift+Space in live hosts) applies the range to the current focus.
  Reversing restores rows outside
  the range, including mixed values.
- `checkbox_pointer(base, phase, x, y, allowed)` toggles on `down` and paints
  that value between successive row hits in group order on `move` and `up`.
  Gaps and outside samples have no hit. Release commits even outside.
  A parent press toggles the group once. `cancel` or Escape restores checks,
  mixed masks, focus and any previous range. Configuration setters cancel
  a pending drag before changing the model.
- `checkbox_key(base, key, allowed)`, `checkbox_tap(base, x, y, allowed)` and
  `checkbox_action(base, i, allowed)` return the affected index or error 1
  for denial, 2 for a miss or 3 for an unsupported key. A targeted action
  preserves focus. Taps include the top and left edges and exclude the
  bottom and right. The last overlapping row wins.
- `checkbox_paint(base)` draws the rows. `checkbox_tree(base, label)` emits
  a JSON group with `painting` and `anchor` (row index or null). Children
  have checkbox roles, labels, bounds, focus, disabled state
  and a checked value of `true`, `false` or `"mixed"`.

The [Rune headless checkbox](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/controls.rs)
uses Space and click activation, skips disabled controls and gives mixed state
precedence. Group shortcuts, ranges and painting are Crude policies.
The gallery pointer hook carries no modifiers for Shift-click. Crude omits
custom callbacks, descriptions, animated hover and native accessibility bridges.
See the [regression tests](../tests/checkbox.oil) for interaction and pixel checks.
