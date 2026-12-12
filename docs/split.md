# Split view

[Field Notes](../examples/split.oil) pairs a collection with a landscape preview.
Tap a thumbnail or use Up/Down to change the picture. Left/Right and the
minus/plus buttons resize the collection by 8 pixels. Page Down/Up changes
it by 32. Home, Enter or Space resets the size and End maximizes it.
Tap the grip or **Hide list** to collapse the collection. Tap the grip
again or **Show list** to restore it. **Hide photo** (`p`) gives the collection
the whole workspace and enlarges its thumbnails. Use **Show photo** or
tap the grip at the far edge to bring the preview back. Hiding either
pane always opens the other.

Tab, Back or the layout button switches between side-by-side and stacked
panes. In the stacked layout, Up/Down resize and Left/Right select. Both
layouts remember their own size and share the selection and hidden side.
The [replay](../tests/split.replay) selects Pine and widens the sidebar to
188 pixels.

- **Save** (`s`) bookmarks the preferred list size for the current axis.
  **Recall** (`r`) reopens both panes at that size. The number on Recall
  starts at the default. Bookmarks last for this visit.
- Drag the grip within six pixels of an achievable midpoint to snap there.
  Drag below half of either pane's minimum to hide it. Drag back to reopen
  or press Escape to undo the entire gesture.
- Double-click the grip or use **Equal** (`=`) to divide the space left
  after the grip. A first tap acts immediately. Tap within four pixels on
  each axis of that original point within 300 ms to equalize. The sidebar
  gets 221 pixels. Stacked panes stop at 104 and 130 to respect their limits.
- **Compact** (`c`) constrains the active layout below its combined minima.
  The panes shrink proportionally. **Expand** restores the preferred size.
  While compressed, resizing cannot shift the open divider, but you can
  still collapse, restore, recall a size or reset the preference.

Build with `tools/build-gallery.sh out/gallery` using a new output path.
Inspect the separator's value, preferred size and bounds with these runs.

```sh
out/gallery tree split pageup tap 207 25
out/gallery tree split pageup s home p r
out/gallery tree split grab 175 160 move 239 160 release 244 160
out/gallery tree split tap 175 160 at 200 tap 175 160
out/gallery tree split end c
out/gallery tree split end c c
```

## Using the component

After creating a surface, reserve `split_cells()` contiguous cells (16)
within 41000–48999 for each [split view](../src/split.oil).

```oil
ensure(split_init(41000, 16, 20, 66, 456, 248, false, 14, 116, 230, 212, 148), "sidebar")
```

- Pass the base and available cell count, then x, y, width, height,
  vertical axis, grip thickness, leading minimum and maximum, trailing
  minimum and initial size. Use `true` to stack top to bottom. Both minima
  and the grip must be positive and fit inside the rectangle. Invalid
  construction returns false without writing. Use the base only after
  successful initialization.
- `split_reflow(base, x, y, w, h)` requires both minima to fit.
  `split_reflow_flexible` takes the same arguments and accepts a grip plus
  at least one pixel per pane. Both reject active drags and preserve the
  preferred size. When `split_squeezed(base)` is true, `split_floor` and
  `split_max` return the same proportional allocation, rounded to the
  nearest pixel. `split_min` still reports the configured leading minimum.
- `split_extent(base)` gives the visible leading size, including zero
  when `split_closed(base)` and the entire available span when
  `split_tail_closed(base)`. Save `split_preferred(base)` in caller storage
  and pass it to `split_action(base, "load", pixels, allowed)` to reopen
  both panes. This clamps to the configured range and leaves Home unchanged.
- `split_bound(base, part, field)` exposes the leading pane, grip and
  workspace as parts 0–2. Fields 0–3 give x, y, width and height.
  `split_hit(base, part, x, y)` excludes the right and bottom edges.
  Draw the pane contents inside those bounds. `split_paint(base, focused)`
  paints the grip only.
- Use `split_key(base, key, allowed)` for axis arrows, Shift arrows
  (`shiftleft`, etc.), `pageup`, `pagedown`, `home`, `enter`, `press`,
  `end`, `collapse`, `restore`, `toggle`, `collapsetail`, `toggletail`,
  `equalize`, `increment` and `decrement`.
  `split_action(base, "set", pixels, allowed)` clamps positive sizes
  to the open range. Zero collapses.
- `split_pointer(base, phase, x, y, allowed)` handles `tap` (toggle),
  `double` (reset) or `grab` followed by `move` and `release`. Route
  captured events outside the grip too. Dragging below half the minimum
  closes the pane. Dragging back reopens it. Use `escape` during capture
  to restore the starting size and open state. For the gallery's two-sided
  collapse, midpoint snap and double-click equalization, use
  `split_track(base, phase, x, y, true, allowed)` throughout a gesture.
- Events return `ok(1)` for the grip. Errors preserve state. Codes 1, 2
  and 3 mean denial, miss and invalid event respectively.

The keyboard steps and drag threshold follow Rune's
[SplitView](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/shell/split.rs)
and [PaneState](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/shell/pane.rs).
The [SplitPane tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/shell/split_pane_tests.rs)
illustrate proportional compression. Crude uses integer pixels, a persistent
grip and a local six-pixel snap zone. It omits a separate third inspector,
RTL reversal, hover previews and animated transitions.
[Component tests](../tests/split.oil) exercise both pointer modes.
