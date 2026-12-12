# Popup menus

The [sky atlas](../examples/menu.oil) opens with **Display** expanded.
Use `press` to hide guide lines. Two Down arrows and Right enter
**Sky Map**. The [ordinary replay](../tests/menu.replay) selects
Cassiopeia and returns to the map row. **Next Map** advances and closes
the menu. **Print** is disabled.

## Try it in the gallery

Each command starts a fresh scene. **F2** adds **Grid**, **Star Glow**,
**Stardust**, **Map Title** and **Crosshair** for the rest of the visit.
It reopens the menu with the current settings intact.

```sh
out/gallery tree menu f2 end
out/gallery tree menu f2 grab 469 80 move 469 333 release 469 333
out/gallery tree menu f2 move 318 168 at 200 move 318 288 at 300
out/gallery tree menu s at 1000 n
out/gallery tree menu s at 1001 n
out/gallery tree menu ctrl+r s k left
out/gallery tree menu move 495 367 shift+f10
```

- End reveals Crosshair. The drag scrolls the same seven-row viewport
  without moving keyboard focus. Substitute `escape` for `release 469 333`
  to cancel the drag.
- The first hover opens Sky Map after 200 ms. The second switches to
  Grid 100 ms later. Times after `at` are absolute milliseconds.
  Use `pointer-leave` to cancel a pending hover.
- At 1,000 ms the prefix is still `sn`, so the miss leaves Star Names
  focused. At 1,001 ms `n` starts a fresh search and finds Next Map.
  Try `s s` to cycle or `s k` to match Sky Map.
- **Ctrl+R** toggles right-to-left layout. Left enters Sky Map and
  Right returns. **Shift+F10** opens at the last in-scene pointer
  position, initially the map center. The final example fits near the
  bottom-right corner. This shortcut stands in for a secondary click.

## Using the menu

Create a surface first. Reserve a disjoint block of `menu_cells(n)`
cells within 41000–48999 for each menu. The block includes the trigger
and state for up to 63 items across all panels. The trigger has ID zero.
Constructors return positive IDs in insertion order. Pass zero as the
parent for a top-level item or the ID from `menu_submenu` for a child.

```oil
let b = 41000;
menu_init(b, menu_cells(4), "VIEW", 24, 16, 120, 180);
let grid = menu_checkbox(b, 0, "GRID", false, true);
let size = menu_submenu(b, "SIZE", false);
let small = menu_radio(b, size, "SMALL", false, true);
let large = menu_radio(b, size, "LARGE", false, false);
```

The last two flags are `disabled` and `checked`. Plain
`menu_item(b, parent, label, disabled)` and submenu constructors take
only the disabled flag. Build while closed. Use `menu_paint(b)` after
painting the backdrop. Embed `menu_dump(b)` as one JSON object. Inspect
`menu_focus(b)`, `menu_focus_visible(b)`, `menu_expanded(b)` (submenu
owner or zero), `menu_is_open(b)` and `menu_checked(b, id)`.

Route events through `menu_key(b, key, allowed)` or
`menu_tap(b, x, y, allowed)`. Programmatic entry points include
`menu_open(b, last, allowed)` and `menu_close(b, allowed)`. Success
returns the invoked item ID or zero for navigation, scrolling,
visibility changes and type-ahead. Errors leave state unchanged.
Code 1 means denied or disabled, 2 means a miss or no enabled target,
and 3 means an unsupported key or pointer phase.

- `press`, `enter`, `space` or `down` opens on the first enabled item.
  `up` opens on the last. After a pointer open, the first `down` reveals
  focus. Arrows wrap and skip disabled items. `home` and `end` jump.
- `right` or activation enters a submenu. A tap opens it immediately
  with focus on its parent. `left` and `escape` return to the parent.
- Checkboxes and radio items keep the panel open. Radio siblings form
  one exclusive group. `menu_check_radio(b, id)` updates it directly.
- Commands, outside taps, the trigger, `tab`, `back` or top-level
  `escape` close the panels and restore button focus.

## Scrolling and input

**06 · Bounded scrolling.** Each panel has its own zero-based
`menu_first(b, owner)`, visible row count `menu_page(b, owner)` and
maximum first index `menu_limit(b, owner)`. Root menus fit above or
below the anchor. Children can use the whole window height. Only full
40-pixel rows appear. The tree retains every item and marks hidden
rows `offscreen` without bounds. Scrollable panels report `first` and
`page`. Navigation reveals its target. `pageup` and `pagedown` count
both endpoints and disabled rows, take at least one enabled step when
possible and stop at the ends. The gallery wheel sends Up and Down.

Use `menu_scroll(b, owner, first, allowed)` to set a clamped offset.
Scrolling a parent out of view dismisses its submenu. Pressing an
offscreen item first reveals it. Tap the track to page, or send
`menu_pointer(b, phase, x, y, allowed)` with `down` on the thumb, then
`move` and `up` or `cancel`. A down miss returns `err(2)` for tap
fallback. During capture route subsequent pointer events to that
menu even outside its bounds. Cancel restores the starting offset,
focus and expansion.

**07 · Hover.** Pass absolute milliseconds to `menu_tick(b, ms)` before
events and while the pointer rests. Earlier timestamps are ignored.
Use `menu_hover(b, x, y, inside)` for permitted motion and pass false
on exit. Both return a repaint flag. Enabled rows take the cursor
immediately. Resting on a submenu opens it after 200 ms. With a child
open, resting on another parent row switches or closes after 100 ms,
including closure on a disabled sibling. Moving into the child or
leaving the rows cancels the pending change. Hover never invokes an
item. Navigation cancels pending hover.

**08 · Type-ahead.** Send one printable non-space ASCII byte per key
while open. Search is case-insensitive and confined to enabled rows in
the focused panel. Repeated letters cycle from the next row. Mixed
prefixes search from the beginning. A miss retains the prefix without
moving focus. Positional navigation, dismissal or more than 1,000 ms
since the last byte resets the prefix. Space activates the item.

**09 · Right-to-left layout.** `menu_set_rtl(b, true)` aligns the
popup to the trigger's right edge, prefers children on the left and
mirrors label alignment, marks, scrollbar and chevrons. Left enters
and Right returns even when a panel flips to fit. Read `menu_rtl(b)`
for the current setting.

**10 · Point opening.** Call `menu_open_at(b, x, y, allowed)` with
physical surface coordinates. The popup starts at the point with no
trigger gap, grows leftward in RTL and flips or shifts to fit. The
tree reports the point and omits the dropdown button while
`menu_context(b)` is true. Dismissal or a normal open restores the
original anchor. The trigger coordinates never change.

## Reference and limits

The [Oil tests](../tests/menu.oil) follow Rune d14c951's
[scroll and submenu cases](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/menu_submenu_keys.rs),
[hover delays](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/menu/wiring.rs),
[key routing](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/input/focus_routing_tests.rs)
and [RTL point placement](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/i18n_rtl.rs).

Crude supports one submenu level and a fixed surface at least 52 pixels
high. The trigger and popup width must fit the surface. Panels reserve
an eight-pixel margin where possible. Narrow windows can force overlap,
with the child taking pointer priority. Labels must fit their width and
contain 1–24 printable ASCII bytes excluding double quotes and
backslashes. RTL changes geometry and controls only. There is no
bidirectional text shaping, diagonal pointer trajectory prediction,
pixel scrolling, native secondary-button routing or external focus
return target.
