# Radio groups

The [waveform picker](../examples/radio.oil) starts on Sine. Try
`tap 340 164 down` to pick Triangle and then skip the locked Pulse row
to Square. Arrows move focus and selection together, wrapping at either
end. `home` and `end` select the first and last enabled items. `press`,
`space` and `enter` check the focused item. Repeating a press leaves
it checked.

## Try the gallery

Build with `tools/build-gallery.sh out/gallery`. Run each line separately
or change `tree` to `png` and redirect output to a file to see the rows.

```sh
out/gallery tree radio pagedown pagedown pageup
out/gallery tree radio m down space end
out/gallery tree radio r left left
out/gallery tree radio grab 52 164 move 52 292 move 340 164 release 340 164
out/gallery tree radio s s at 500 q at 1501 t r
```

1. Page Down jumps two rows, skips Pulse and clamps at Square. Page Up
   returns to Triangle. Exactly one enabled row has `tabIndex` 0.
2. M toggles manual activation. Space checks Triangle, then End moves
   the cyan outline to Square. The amber dot stays on Triangle. Use
   Tab or Shift+Tab to return to the checked item.
3. R switches direction. In RTL, Left advances twice to Square. The
   indicator, label and trace exchange sides. Up and Down keep their order.
4. A press arms Triangle, disarms over Square and rearms on return.
   Releasing back on Triangle checks it. Release elsewhere or use
   `escape` to cancel. Stop before release to inspect `captured` and `pressed`.
5. S cycles between Square and Sine. Q extends the underlined prefix
   to SQ. After more than 1,000 ms since the last match the next search
   starts fresh. TR finds Triangle. Matching label text takes priority
   over the R shortcut.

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
  `"vertical"`. `radio_set_rtl(base, rtl)` changes only direction and
  resets search. RTL mirrors row content and reverses Left and Right.
- `radio_roving(base, page_size, typeahead)` opts into page keys and
  ASCII label search. Defaults are 0 (pages off) and false. A page
  counts physical rows and seeks enabled rows in the direction of
  travel first, then backwards. Pages never wrap. Repeated initials
  cycle even with arrow wrapping off. A missed prefix returns 3 and
  leaves the previous match and deadline intact. Call `radio_tick(base,
  ms)` with absolute milliseconds. It returns true once on expiry.
- `radio_set_manual(base, true)` makes arrows, pages, Home, End and
  search move focus alone. Activation or a tap commits. `escape` outside
  capture restores entry focus and clears search when routed to the group.
- `radio_pointer(base, phase, x, y, allowed)` accepts `down` on an enabled
  row followed by `move` events and `up` or `cancel`. Only release on the
  owner commits. Cancellation returns `ok(512)`. During capture, taps,
  keys and extra downs return 3. Blur or disabling the owner cancels.
  `radio_capture(base)` reports the owner or 512.
- `radio_selected(base)`, `radio_focused(base)` and `radio_find(base, key)`
  use 512 for no match. `radio_paint(base)` draws the rows.
  `radio_tree(base)` emits JSON with a named radiogroup, selected key
  or null, radio names, keys, bounds, checked, disabled and focused
  states, set size, positions and the roving tab index. It also reports
  direction, activation mode, active prefix and pointer state.

The [Oil implementation](../src/radio.oil) follows Rune's
[radio groups](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/radio.rs)
and [roving focus](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/roving.rs).
Rune's pinned radio handler skips page keys and typeahead. These options
adapt the general roving controller. Manual activation is an extension.
Search collapses repeated initials to one byte and keeps only matching
prefixes. RTL leaves ASCII glyph order intact. The control uses result
values in place of callbacks and exposes headless JSON.
Capacity is 1–124, subject to available space. Each row must fit the
surface and measure at least 96 × 36 pixels, with 72 pixels plus 12 per
label byte in width. Names, keys and labels accept 1–48, 1–16 and 1–45
printable ASCII bytes respectively, excluding double quotes and backslashes.
The built-in font covers a subset. Invalid construction stops the program.
