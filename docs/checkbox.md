# Checkboxes

In the [transit map](../examples/checkbox.oil), use `tab` and `back` to
cycle through enabled rows. Activate with `space`, `press` or a tap anywhere
in the row. Try `press tap 102 246` to show parks and hide stops.
The locked base map stays visible. The counter includes only editable layers.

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
- `checkbox_key(base, key, allowed)`, `checkbox_tap(base, x, y, allowed)` and
  `checkbox_action(base, i, allowed)` return the affected index or error 1
  for denial, 2 for a miss or 3 for an unsupported key. A targeted action
  preserves focus. Taps include the top and left edges and exclude the
  bottom and right. The last overlapping row wins.
- `checkbox_paint(base)` draws the rows. `checkbox_tree(base, label)` emits
  a JSON group with checkbox roles, labels, bounds, focus, disabled state
  and a checked value of `true`, `false` or `"mixed"`.

The [Rune headless checkbox](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/controls.rs)
uses Space and click activation, skips disabled controls and gives mixed state
precedence. Crude supplies its own selection policy and fixed marks. It omits
custom callbacks, descriptions, animated hover and native accessibility bridges.
See the [regression tests](../tests/checkbox.oil) for interaction and pixel checks.
