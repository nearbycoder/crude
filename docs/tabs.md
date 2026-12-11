# Tabs

[Star Atlas](../examples/tabs.oil) uses manual activation. Left and Right move
the ivory focus outline. Enter or Space opens that planet and moves the amber
selection bar. A tap opens a tab immediately. Mist is disabled. Tab and
Shift+Tab cycle between the strip and the active panel. The replay
`tap 184 88 right press` opens Ember, focuses Tide, then opens Tide.

## Building a strip

Reserve `tabs_cells(n)` consecutive cells in 41000–48999 for each independent
strip. After setting the surface, call the [Oil module](../src/tabs.oil) as
in this two-tab example.

```oil
tabs_init(41000, 2, 24, 66, 448, 256, false, true, true);
tabs_add(41000, "MAP", "Flight path", false);
tabs_add(41000, "LOG", "Flight log", false);
tabs_paint(41000)
```

- `tabs_init(base, n, x, y, w, h, vertical, automatic, wrap)` takes the
  whole component rectangle. Provide exactly 1–32 items with
  `tabs_add(base, label, description, disabled)`. The first enabled item
  starts selected. For a different initial tab use `tabs_select(base, i, true)`.
- Horizontal strips need at least 40 pixels per tab and 88 total height.
  Vertical strips need 164 total width and 36 pixels per tab. Labels must
  fit their tab at six pixels per character plus 16 pixels padding.
  Use 1–24 printable ASCII bytes for labels, up to 80 for descriptions and
  1–80 for the tablist name. Double quotes and backslashes are rejected.
  Use the Crude pixel alphabet for visible labels. Invalid construction faults.
- `tabs_paint(base)` draws the triggers and active panel frame. The caller
  draws content for `tabs_selected(base)` within the panel. Read x, y, width
  and height with `tabs_bound(base, i, axis)` for axes 0–3. Index `n` denotes
  the panel rectangle. With every tab disabled, both `tabs_selected` and
  `tabs_cursor` return `n` and there is no active panel.
- `tabs_key(base, key, allowed)` supports `left` and `right` or vertical
  `up` and `down`, plus `home` and `end`. Movement skips disabled tabs.
  Cross-axis arrows leave focus in place. Automatic mode selects on movement.
  Manual mode waits for `press`, `enter` or `space`. The two-stop focus cycle
  uses `tab` or `back`, returning to the selected trigger. While
  `tabs_in_panel(base)` is true, other keys are left for the caller.
- `tabs_tap(base, x, y, allowed)` uses the full trigger rectangle, excluding
  the bottom and right edges. Successful actions return the zero-based tab
  index. Errors 1 (denied or disabled), 2 (miss or no target) and 3
  (unhandled key) preserve state.
- `tabs_tree(base, label)` prints one JSON object. Each tab's `controls` and
  panel's `labelledBy` link stable keys derived from the base and index.

The behavior follows [Rune's headless Tabs and its tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/tabs.rs).
Crude retains inactive panels as hidden inspection nodes so every link
resolves. Layout uses equal slots, with integer rounding. This subset has
no custom keys, scrolling, reordering or nested focus traversal.
