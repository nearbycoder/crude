# Postcards

Choose an album, change the light and add or remove a filter. The
[example](../examples/segmented.oil) uses three independent strips.
Album counts appear in badges. Mesa has no photos and is disabled.

```sh
out/gallery tree segmented
out/gallery png segmented right right tab right tap 296 308 > fjord.png
out/gallery tree segmented tap 459 74
```

The second command selects Fjord, Night and Snow. Press Space again to
clear Snow. The third pages the albums without changing selection.
Tab and Shift+Tab (`back`) cycle through rows. Arrows, Home and End
move within a row. The white outline marks focus and mint marks selection.
The filter row waits for Space, Enter or a tap.

## Pointer and motion

Press and release on the same option to pick it. Moving away removes
the highlight and moving back restores it. Release outside, release on
another row or press Escape to cancel. Hovering does not move focus.
Try the following events in the gallery or append them to a replay.

| Gallery events after `segmented` | Result |
|---|---|
| `grab 296 308 move 80 80 release 270 312` | Pick Snow on release |
| `grab 296 308 release 900 800` | Leave filters unchanged |
| `grab 459 74 escape` | Cancel a page |
| `move 210 75` | Highlight Alpine |
| `move 347 72 at 600` | Show Mesa and its “No photos” explanation |
| `move 437 72 at 600` | Show the partially visible Fjord label |
| `move 347 72 at 600 pointer-leave` | Dismiss the hint |
| `m right at 70 left at 115` | Reverse the slide partway through |
| `m right at 50 r` | Settle on Alpine immediately |

Use `png` for visual feedback and `tree` to inspect committed choices.
The gallery takes absolute times in milliseconds. M toggles indicator
motion, initially off. R toggles reduced motion and takes precedence
over M. JSON scripts use `down`, `move`, `up`, `cancel` and `pointer-leave`.

## Model

The [Oil module](../src/segmented.oil) uses caller-owned storage. Reserve
`segmented_cells(capacity)` consecutive cells within 41000..48999, up to
62 items. Set up the surface before layout. This example builds automatic
tabs that share a panel supplied by the caller.

```oil
segmented_init(41000, 3, "tabs", false);
segmented_add(41000, "General", "", "", true, false);
segmented_add(41000, "Locked", "", "", false, true);
segmented_add(41000, "Security", "081c3e7f3e1c08", "2", false, false);
segmented_meta(41000, 0, "", "F3", "detail");
segmented_meta(41000, 2, "2 alerts", "", "detail");
segmented_layout(41000, 24, 48, 320, 40, 1);
segmented_paint(41000, true)
```

| Mode | Navigation | Activation | Accessible roles and state |
|---|---|---|---|
| `radio` | Focus and select | Pick one | radio-group / radio-button, checked |
| `tabs` | Focus and select | Pick one | tab-list / tab, selected |
| `manual` | Focus only | Pick one | tab-list / tab, selected |
| `toggle` | Focus only | Pick one | group / button, pressed |
| `multi` | Focus only | Flip independently | group / button, pressed |

The last argument of `segmented_init` allows an existing single choice to
clear on repeat activation. With `false`, the chosen item stays selected.
An initially empty strip stays empty until a pick. Pass one selected item
for a required initial choice. Multi ignores the flag.

- `segmented_add(base, label, icon, badge, selected, disabled)` appends
  an item. Use printable ASCII with a nonempty label up to 24 bytes and
  badge up to five. An icon is empty or seven two-digit lowercase hex
  rows, top first, low bit on the left, each from 00 through 7f.
- `segmented_meta(base, i, description, shortcut, controls)` supplies
  optional strings of up to 48, 12 and 24 bytes. A shortcut is a hint.
- Before layout, use `segmented_options(base, axis, rtl, wrap, enter, icons_only)`.
  Defaults are `"horizontal", false, true, true, false`. Vertical stacks
  the items. `"both"` accepts either axis on a row. RTL mirrors the row,
  horizontal arrows and chevrons. Tabs always accept Enter. Icons-only
  mode keeps accessible labels and shows text wherever an icon is missing.
- `segmented_layout(base, x, y, w, h, pitch)` takes a viewport in the
  surface. Pitch 0 fills it with equal shares. Pitch 1 fits the widest
  item, including decorations. Other pitches specify 24..2048 pixels per
  segment. Fixed and fitted rows shrink to their content where possible.
  Vertical groups divide the height equally. Allow at least 24 pixels on
  each axis per segment and at least 80 pixels of viewport for overflow.
  Layout resets focus to the first enabled selection or first enabled item.
- `segmented_key`, `segmented_tap`, `segmented_activate` and `segmented_pointer`
  take the base first and an allowed flag last. Pass a key name, x and y,
  a zero-based index, or a phase and x and y respectively. Pointer phases
  are `tap`, `move`, `grab`, `release` and `cancel`. Release activates only
  the captured target. Keys include `space`, `press`, `enter`, the arrows,
  `home`, `end` and, on tabs, `pageup` and `pagedown` in steps of ten.
  Disabled items are skipped. Use `segmented_set_disabled(base, i, disabled)`
  or `segmented_group_disabled(base, disabled)` to change availability.
- Successful events return an index or 512 for a pointer operation without
  activation. Errors 1, 2 and 3 mean denied or disabled, miss or no target,
  and unsupported input or invalid phase respectively. Denied events
  leave selection, focus, scroll, hover and capture intact.
- Read `segmented_cursor(base)` and `segmented_selected(base)` for the
  cursor and first selection. Both use 512 for none. Read each
  `segmented_checked(base, i)` for multi. On group entry, call
  `segmented_focus(base, segmented_entry(base))`. The host owns Tab order.
  Pass the same focus flag to `segmented_paint(base, focused)` and
  `segmented_tree(base, label, focused)`. The latter writes a JSON object
  without a newline for embedding. Item keys use the base and index.

## Hosting feedback

Allocate using `segmented_cells` for each strip. Its header now needs
four extra cells. Existing item capacity and the 62-item limit still apply.

- Send uncaptured moves and exits to `segmented_hover(base, x, y, inside)`
  for each strip. It reports a target change. `segmented_hovered(base)`
  and `segmented_capture(base)` return an item index, 512 for none, or
  513 and 514 for the start and end chevrons. Route captured events to
  the original strip until release or cancel.
- Pass **elapsed** milliseconds to `segmented_advance(base, elapsed)` for
  each strip. Repaint on input or when it returns true. Finish each frame
  with `segmented_paint_tip(base)` after painting all neighbouring controls.
  `segmented_tip(base)` returns the open item's index or 512.
- A 600 ms hover shows the full label for disabled, clipped, truncated
  and icon-only options, and options with a shortcut. A description adds
  a second line. Disabled items without a description show “Disabled”.
  Moving within an item preserves the timer. Leaving or changing targets
  resets it. The example also clears hints on Escape and successful
  presses. Hints reuse the accessible label and metadata, take no input
  and add no focus stops.
- Call `segmented_motion(base, animate, reduced)` to opt in or change the
  motion policy. Selection, focus, scrolling and the tree update immediately.
  The indicator slides between single choices over 250 ms. A new choice
  starts from its current position. Enabling reduced motion, switching
  animation off or laying out again ends a slide immediately. First picks,
  clearing a choice and independent multi selections always settle directly.

## Overflow and scope

The 28-pixel chevrons intercept taps only when more than one pixel is
hidden at their edge. They stay outside the tree and focus order. A page
moves by the viewport minus 56 pixels, at least half a viewport rounded up,
clamped to the scroll limits. Keyboard movement reveals the target and
reserves space for chevrons where possible. `segmented_offset(base)` counts
pixels from the logical start. `segmented_bound(base, i, axis)` gives the
viewport-clipped x, y, width or height for axes 0..3. Fully scrolled-out
items remain in the tree with zero visible width.

Each visible chevron has a 17-pixel opaque outer backing and an 11-pixel
fade over the clipped content. The whole 28-pixel region takes presses.
The same hidden-edge test controls painting and hit testing, including RTL.

The painter uses Crude's bitmap font and fixed colors. Tight widths can
shrink or truncate text and omit badges. Hints fit the gallery surface
and may clip on smaller surfaces. They open on hover only, with a fresh
delay per target. Crude uses integer cubic easing for the indicator and
immediate paging and hover changes. It omits Rune's spring velocity,
animated chevron opacity, arbitrary trailing views and font shaping.

## Checks

[Standalone tests](../tests/segmented.oil) cover selection, focus,
direction, cross-row capture, hover, timed hints, interrupted and reduced
motion, clipping, mirrored fades, denials and rendered pixels.
The [optional comparison](../tests/segmented-reference.py) needs Python 3,
Rust and a local Rune checkout at `d14c95174d9eaa414724c7c3fc16035a522790fd`.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 python3 tests/segmented-reference.py ../rune
```

It compiles extracted Rune functions for 24 `next_selected` cases and 960
`resolve_step` cases across all five-item disabled masks, both wrap settings
and every enabled starting index. It also compares 250 offsets and edge
states using Rune's `hidden_edges` and page arithmetic with no pending
animation target. It checks the tooltip and SNAP durations and samples
56 backing columns using Rune's gradient stops rounded to whole pixels
over Crude's colors. It does not run the full Rune runtime or renderer.
