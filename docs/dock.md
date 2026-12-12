# Signal Desk

Arrange four audio displays in a 496 × 368 workspace. Each tab holds a
panel. A pane shows one tab at a time. Move the split dividers to resize
panes, or drag a tab to rearrange the workspace. The audio displays use
deterministic sample graphics.

```sh
out/gallery tree dock tap 114 71 right tab down
out/gallery png dock grab 302 120 release 338 120 > wider.png
out/gallery png dock grab 114 71 move 21 150 > preview.png
out/gallery tree dock grab 114 71 release 21 150
out/gallery tree dock grab 345 72 release 154 170
```

- Tap a pane or tab to focus it. Tab and Shift+Tab (`back`) cycle through
  visible panels in ID order. The focused tab has a mint underline.
- Left and Right move the nearest enclosing vertical divider by 8 pixels.
  Up and Down move a horizontal divider. Tap a divider to reset its ratio.
  Escape cancels a drag.
- Drop a tab in a pane's center to join it, or in the outer quarter to
  split it in half. The outermost 10 pixels of the workspace take priority
  and request a quarter of the full width or height. The amber outline
  shows the resulting pane after applying size limits and removing an
  empty source pane. Releasing outside or without a valid target cancels.
- `h` hides the focused pane or brings back the hidden pane. `s` or
  `press` toggles solo. `x` or `delete` closes the focused panel.
  Home resets the whole desk, including closed panels. The toolbar offers
  the same actions.

## Model

[The model](../src/dock.oil) only needs the arithmetic and cell helpers in
[surface.oil](../src/surface.oil). The [scene](../examples/dock.oil) uses
the usual gallery sources through slider.oil. It keeps the live model at
41000, input state at 41800 and an independent preview model at 42000.

Reserve `dock_cells()` (768) consecutive cells inside 41000..48999. Use a
separate range per model. The first 384 cells hold the committed state
and the other 384 stage edits. Start with an empty workspace.

```oil
ensure(dock_init(41000, 768, 16, 58, 464, 268, 12, 104, 64), "workspace");
let first = dock_at(41000, 10, 101, 0, 5, 5000);
let right = dock_at(41000, 20, 102, 10, 2, 3800);
ensure(dock_add_tab(41000, 10, 103), "tab");
```

`dock_init(base, capacity, x, y, width, height, grip, minWidth, minHeight)`
accepts positive leaf minima, a nonnegative divider thickness and dimensions
with right and bottom coordinates at most 65535. Check the returned boolean
before using the model. Drawing callers must fit the box to their surface.

### Edits

Pane IDs and panel IDs are separate sets of nonzero unsigned integers.
Each ID is unique in its set. Preserve these IDs across edits. Tree
positions can change after every insertion, move, swap or removal.

`dock_at(base, pane, firstPanel, targetPane, edge, incomingShare)` moves
a whole pane when firstPanel is zero. For a new pane supply a fresh pane
ID and a fresh panel ID. Target zero addresses the workspace root. Edge
codes 1 through 5 mean left, right, top, bottom and center. Center swaps
existing panes or replaces a leaf with a new pane. A replacement discards
the old tab group, so read its IDs before the call if needed. Center on a
split root and self-drops are no-ops.

| Result | Meaning |
|---|---|
| ok(0) | Unchanged |
| ok(1) | Inserted |
| ok(2) | Moved |
| ok(3) | Swapped |
| ok(4) | Replaced |
| err(2) | Target missing |
| err(3) | Invalid edge, ID or duplicate |
| err(4) | Insufficient room or pane capacity |

- `dock_add_tab(base, pane, panel)` appends and selects a panel.
  `dock_activate(base, panel)` selects a tab in its pane.
- `dock_join(base, panel, targetPane)` moves a panel to the end of another
  pane, or selects it in its current pane.
- `dock_split_tab(base, panel, freshPane, targetPane, edge, incomingShare)`
  detaches one tab into a fresh pane using a directional edge. A single-tab
  pane keeps its ID. Results follow the table above.
- `dock_close(base, panel)` selects the successor of a closed active tab,
  falling back to its predecessor. Removing the last tab removes the pane.
  `dock_remove(base, pane)` removes all its tabs and promotes its sibling.
  The last pane leaves an empty root.
- `dock_view(base, soloPane, hiddenPane)` maximizes one pane and can
  collapse one other pane. Use zero for either unset ID and (0, 0) to
  restore the complete layout. Directional pane drops clear solo.

The boolean edits return false on rejection. Failed structural changes
preserve the committed tree. The scene checks permissions before editing
and returns err(1) on denial, err(2) on a miss and err(3) for invalid input.

### Layout and hit testing

Use `dock_node(base, i)` for preorder positions below `dock_nodes(base)`.
`dock_find(base, pane)` and `dock_owner(base, panel)` return a node address
or zero. Pass only current, nonzero addresses to the node accessors.

- `dock_kind(n)` returns 0 for a leaf, 1 for columns or 2 for rows.
  `dock_id(n)` reads a leaf's pane ID or a split's first-child share.
  Follow a split with `dock_first(n)` and `dock_second(n)`. Read a leaf with
  `dock_tabs(n)`, `dock_active(n)` and zero-based `dock_tab(n, i)`.
- `dock_reflow(base, x, y, w, h)` resizes the workspace. The layout
  propagates subtree minima bottom up, reserving space for restoration.
  `dock_set_ratio(base, split, share)` and `dock_resize(base, split, pixels)`
  set the first child's size. Shares use ten-thousandths clamped to
  500..9500. Divide the space remaining after the grip, round to nearest
  pixel with halves up, then clamp to leave room for both children.
- `dock_visible(base, n)` and `dock_bound(base, n, field)` describe each
  visible leaf or separator. Fields 0..3 give x, y, width and height.
  Hidden bounds are zero. `dock_hit(base, x, y)` tests those half-open
  rectangles and returns a node address or zero.
- `dock_zone(x, y, w, h, amount, outer)` uses local coordinates, including
  the far edge. Set outer for a pixel band, otherwise supply the normalized
  leaf fraction in ten-thousandths (2500 by default in the scene). Returns
  an edge code or zero. Equal distances prefer left, right, top, bottom.

## Reference and limits

Rune's [dock model](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/dock.rs)
has single-ID leaves. Tab grouping, explicit hide, pixel minima and grips
are Crude extensions. This implementation supports eight panes and twelve
tabs per pane. It uses integer coordinates and fixed precision shares.
Rounding and exact corner ties can differ from floating point. It omits
serialization, arbitrary tree import and sanitization, filtering by
predicate and cross-window drags.

[The Oil tests](../tests/dock.oil) include the four nested edge splits,
swap, replacement, self-drop, maximize, move, collapse and zone cases
from Rune's dock tests. For an optional differential check, run
`tests/dock-reference.sh /path/to/rune` at the linked revision with
a Rust 2024 compiler. It compares outcomes, solo IDs and preorder trees
after 400 operations, plus 4,690 zone checks on and around a 64 × 32 box.
Set `QEMU_AARCH64` on x64 to repeat the comparison on ARM64. This check
does not compare rendering or the Crude extensions.
