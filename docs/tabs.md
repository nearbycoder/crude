# Tabs

[Star Atlas](../examples/tabs.oil) uses manual activation. Left and Right move
the ivory focus outline. Enter or Space opens that planet and moves the amber
selection bar. A tap opens a tab immediately. Mist is disabled. Tab and
Shift+Tab cycle between the strip and the active panel. The replay
`tap 184 88 right press` opens Ember, focuses Tide, then opens Tide.

Tap the × or press Delete to close a planet. R or the Restore button
reopens the last one. D disables the focused planet and E enables the
first disabled open planet except Mist. S or + Scan increments the active
planet's count up to 99. Each count survives switching and closing tabs.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree tabs right delete                            # Halo stays open, Tide gets focus
out/gallery tree tabs right press delete delete r             # Tide restored, Ember still closed
out/gallery tree tabs right d left right press               # skip disabled Ember, open Tide
out/gallery tree tabs s s right press s left press           # Halo 2, Ember 1, Tide unmounted
out/gallery tree tabs grab 230 88 move 184 88 escape grab 184 88 release 184 88
```

The final replay cancels a close press and then opens Ember. Stop after
`move 184 88` to inspect the captured, unpressed close button.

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
  Use `tabs_add_item(base, label, description, disabled, true)` to opt into
  closing. Budget 44 pixels of padding for a closable label.
- Horizontal strips need at least 40 pixels per tab and 88 total height.
  Vertical strips need 164 total width and 36 pixels per tab. Labels must
  fit their tab at six pixels per character plus 16 pixels padding by default.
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
  `tabs_in_panel(base)` is true, only that cycle and a pending restore apply.
- `tabs_close(base, i, allowed)` or `delete` on the strip removes an enabled
  closable tab and its panel from layout and the tree. `tabs_open(base, i)`
  and `tabs_open_count(base)` report membership. Original indices and keys
  stay stable. Closed bounds have zero size. `tabs_last_closed(base)` returns
  the most recent closed index or `n`. `tabs_restore(base, allowed)` or `r`
  reopens and selects it. Repeat to unwind earlier closes.
- `tabs_set_disabled(base, i, disabled, allowed)` updates an open tab.
  Closing or disabling repairs lost focus and selection independently,
  preferring the next enabled tab, then the nearest previous one. Losing the
  active panel returns focus to the strip. Enabling the first available tab
  after an empty selection selects it.
- `tabs_mounted(base, i)` becomes true on first activation. Only then read
  `tabs_value(base, i)`. `tabs_set_value(base, value, allowed)` writes the
  selected panel's retained integer, initially zero. Setup resets all state.
- `tabs_tap(base, x, y, allowed)` uses the full trigger rectangle, excluding
  the bottom and right edges. The 24 × 24 close target takes precedence.
  `tabs_pointer(base, phase, x, y, allowed)` captures on `down`, updates
  pressed feedback on `move`, and commits only on `up` over the original
  target. `cancel` discards the press. Other actions return error 3 during capture.
  Successful actions return the original zero-based tab index. Errors 1
  (denied, disabled or protected), 2 (no target) and 3 (busy or unhandled)
  preserve state.
- `tabs_tree(base, label)` prints one JSON object. Each tab's `controls` and
  panel's `labelledBy` link stable keys derived from the base and index.

The behavior follows [Rune's headless Tabs and its tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/tabs.rs).
The replacement rule follows [Rune's next_enabled_after_close](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/tab_strip.rs#L75-L102).
Restore history and the retained integer are Crude extensions. Crude keeps
hidden inspection nodes even before mounting so every open tab's link
resolves. Layout uses equal slots with integer rounding. This subset has no
custom keys, scrolling, reordering or nested focus traversal.
