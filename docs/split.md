# Split view

[Field Notes](../examples/split.oil) pairs a collection with a landscape preview.
Tap a thumbnail or use Up/Down to change the picture. Left/Right and the
minus/plus buttons resize the collection by 8 pixels. Page Down/Up changes
it by 32. Home, Enter or Space resets the size and End maximizes it.
Tap the grip or **Hide list** to collapse the collection. Tap the grip
again or **Show list** to restore it.

Tab, Back or the layout button switches between side-by-side and stacked
panes. In the stacked layout, Up/Down resize and Left/Right select. Both
layouts remember their own size and share the selection and open state.
The [replay](../tests/split.replay) selects Pine and widens the sidebar to
188 pixels.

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
- `split_reflow(base, x, y, w, h)` preserves the preferred size when space
  is tight. It rejects invalid rectangles and active drags. Read
  `split_extent`, `split_min`, `split_max` and `split_closed` with the base.
- `split_bound(base, part, field)` exposes the leading pane, grip and
  workspace as parts 0–2. Fields 0–3 give x, y, width and height.
  `split_hit(base, part, x, y)` excludes the right and bottom edges.
  Draw the pane contents inside those bounds. `split_paint(base, focused)`
  paints the grip only.
- Use `split_key(base, key, allowed)` for axis arrows, Shift arrows
  (`shiftleft`, etc.), `pageup`, `pagedown`, `home`, `enter`, `press`,
  `end`, `collapse`, `restore`, `toggle`, `increment` and `decrement`.
  `split_action(base, "set", pixels, allowed)` clamps positive sizes
  to the open range. Zero collapses.
- `split_pointer(base, phase, x, y, allowed)` handles `tap` (toggle),
  `double` (reset) or `grab` followed by `move` and `release`. Route
  captured events outside the grip too. Dragging below half the minimum
  closes the pane. Dragging back reopens it. Use `escape` during capture
  to restore the starting size and open state.
- Events return `ok(1)` for the grip. Errors preserve state. Codes 1, 2
  and 3 mean denial, miss and invalid event respectively.

The keyboard steps and drag threshold follow Rune's
[SplitView](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/shell/split.rs)
and [PaneState](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/shell/pane.rs).
Crude uses integer pixels and reserves a separate grip even when collapsed.
The scene driver delivers taps. [Component tests](../tests/split.oil)
exercise full drag sequences. This two-pane subset omits a trailing
inspector, RTL reversal, hover previews and animated transitions.
