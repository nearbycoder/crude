# Radio groups

The [waveform picker](../examples/radio.oil) starts on Sine. Try
`tap 340 164 down` to pick Triangle and then skip the locked Pulse row
to Square. Arrows move focus and selection together, wrapping at either
end. `home` and `end` select the first and last enabled items. `press`,
`space` and `enter` check the focused item. Repeating a press leaves
it checked.

## Using the control

After creating the surface, reserve `radio_cells(capacity)` consecutive
cells in 41000–48999 for each group. Use disjoint regions and pass the
same starting index to each operation.

```oil
radio_group(41000, 2, "Waveform", 24, 72, 448, 56, 8);
radio_item(41000, "sine", "Sine", true, false);
radio_item(41000, "square", "Square", false, false)
```

- `radio_group(base, capacity, name, x, y, width, rowHeight, gap)` resets
  the group. Append `radio_item(base, key, label, checked, disabled)` with
  unique keys and at most one checked item. Focus starts on the checked
  item if enabled, otherwise the first enabled item.
- `radio_key(base, key, allowed)`, `radio_tap(base, x, y, allowed)` and
  `radio_select(base, index, allowed)` return the zero-based index or an
  error. Denied or disabled targets return 1, misses 2 and unsupported
  keys 3. Rejections preserve state. Row hit boxes exclude gaps and
  the bottom and right edges.
- `radio_blur(base)` clears focus. Route `tab` or `back` to the group on
  entry to restore focus without changing the selection. The host owns
  traversal between groups. `radio_set_disabled(base, index, disabled)`
  and `radio_set_group_disabled(base, disabled)` preserve the checked value.
- `radio_options(base, axis, wrap, rtl, press_on_return)` defaults to
  `"both", true, false, true`. Axis can also be `"horizontal"` or
  `"vertical"`. RTL reverses Left and Right. Layout stays vertical.
- `radio_selected(base)`, `radio_focused(base)` and `radio_find(base, key)`
  use 512 for no match. `radio_paint(base)` draws the rows.
  `radio_tree(base)` emits JSON with a named radiogroup, selected key
  or null, radio names, keys, bounds, checked, disabled and focused
  states, and the roving tab index.

The [Oil implementation](../src/radio.oil) follows Rune's
[radio groups](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/radio.rs)
and [roving focus](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/roving.rs).
It uses result values in place of callbacks and exposes headless JSON.
Capacity is 1–124, subject to available space. Each row must fit the
surface and measure at least 96 × 36 pixels, with 72 pixels plus 12 per
label byte in width. Names, keys and labels accept 1–48, 1–16 and 1–45
printable ASCII bytes respectively, excluding double quotes and backslashes.
The built-in font covers a subset. Invalid construction stops the program.
