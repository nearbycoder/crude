# Popup menus

The [sky atlas](../examples/menu.oil) opens with **Display** expanded.
Press `press` to hide the guide lines. Use `down` twice and `right` to
enter **Sky map**. The [replay](../tests/menu.replay) selects Cassiopeia
and returns focus to the map row. **Next map** advances and closes the
menu. **Print** demonstrates a disabled command.

## Using the menu

Create a surface first. Give each menu its own contiguous block of
`menu_cells(n)` cells within 41000–48999 for up to 63 items across all
panels. The button occupies ID zero. The constructors return positive
IDs in insertion order. Pass zero as the parent for a top-level item,
or the ID from `menu_submenu` for a child.

```oil
let b = 41000;
menu_init(b, menu_cells(4), "VIEW", 24, 16, 120, 180);
let grid = menu_checkbox(b, 0, "GRID", false, true);
let size = menu_submenu(b, "SIZE", false);
let small = menu_radio(b, size, "SMALL", false, true);
let large = menu_radio(b, size, "LARGE", false, false);
```

The last two constructor flags are `disabled` and `checked`. Plain
`menu_item(b, parent, label, disabled)` and submenu constructors take
only the disabled flag. Build while closed. Use `menu_paint(b)` after
painting the backdrop. Embed `menu_dump(b)` as one JSON object. Inspect
`menu_focus(b)`, `menu_focus_visible(b)`, `menu_expanded(b)` (submenu
owner or zero), `menu_is_open(b)` and `menu_checked(b, id)`.

Route events through `menu_key(b, key, allowed)` or
`menu_tap(b, x, y, allowed)`. Programmatic entry points include
`menu_open(b, last, allowed)` and `menu_close(b, allowed)`. Success
returns the invoked item ID, or zero for focus and visibility changes.
Errors leave state unchanged. Code 1 means denied or disabled,
2 means a miss or no enabled target, and 3 means an unsupported key.

- `press`, `enter`, `space`, or `down` opens on the first enabled item.
  `up` opens on the last. After a pointer open, the first `down` reveals
  focus. Arrows wrap and skip disabled items. `home` and `end` jump.
- `right` or activation enters a submenu. A tap opens it with focus on
  its parent. `left` and `escape` return to the parent.
- Checkboxes and radio items keep the panel open. Radio siblings form
  one exclusive group. `menu_check_radio(b, id)` updates it directly.
- Commands, outside taps, the trigger, `tab`, `back`, or top-level
  `escape` close all panels and restore button focus.

## Scope

This follows Rune's [menu tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/menu/tests.rs)
and [submenu interactions](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/menu/item.rs)
for a single trigger with one level of submenus. Crude uses a fixed
surface and 40-pixel rows. Panels flip above or to the left when space
requires. Construction checks available space and rejects labels beyond
24 printable ASCII bytes, double quotes, backslashes or labels too wide for
the panel. There is no scrolling, timed hover, typeahead, right-to-left
layout or external focus target. [Tests](../tests/menu.oil) exercise
keyboard and pointer behavior, focus return, storage bounds and pixels.
