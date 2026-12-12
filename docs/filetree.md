# Changed files

The [file tree](../src/filetree.oil) builds a sorted outline from relative
paths. The [example](../examples/filetree.oil) shows eight rows at a time,
with additions in green and removals in red. The initial selection is
`src/ui/tree/model.oil`. Expand `assets/icons` to load its three SVG entries.

```sh
out/gallery tree filetree r o w
out/gallery png filetree tap 115 76 right down enter end > changes.png
out/gallery tree filetree end tap 21 60
```

- Type to filter by displayed name, including the slash in a compact label.
  Backspace removes a character and Escape clears the filter.
- Up and Down move without wrapping. Home and End jump to the ends.
  Page Up and Page Down keep one row of context.
- Right expands or enters a folder. Left collapses or goes to its parent.
  Enter, Space and Press toggle a branch or record a leaf as opened.
  Tapping a row selects it and toggles it if expandable.
- The tree reports full paths as IDs, the active descendant, selection,
  last opened path and first row. Its children include the visible outline,
  with one-based levels and sibling positions. Rows outside the viewport
  have null bounds.

## Multiple selection

Tap **Multi** or press Ctrl+M. Ctrl+Up and Ctrl+Down move the cursor
independently of selection. Ctrl+Space toggles just that row, including
folders, without opening it. Ctrl+A adds every row in the current outline.
Plain navigation, a row tap or a reveal selects one row again.

Hold Shift with Up, Down, Home, End, Page Up or Page Down to select the
inclusive range from the anchor. Reverse direction to shrink the range or
cross the anchor. Plain selection and individual toggles set a new anchor.
The same six keys with Ctrl move only the cursor.

```sh
out/gallery tree filetree multi ctrl+end ctrl+space
out/gallery tree filetree multi shift+down shift+down shift+up
out/gallery tree filetree multi shift+down r e a
out/gallery tree filetree multi shift+down ctrl+home right
out/gallery tree filetree multi shift+down ctrl+up ctrl+up enter
```

The last three examples hide two selected files with a filter, insert lazy
children above them, and close their parent. Selection follows paths through
all three changes. A collapse moves any descendant cursor or anchor to the
folder. Filtering clears a hidden cursor and resets a hidden anchor to the
remaining cursor, if any. A fresh range replaces the whole selection,
including hidden members. With no visible anchor it selects its target alone.

In multi mode the tree reports `multiselectable`, `anchor` and `selectedIds`
in full tree order. Hidden members stay in that list. Only visible outline
rows appear in `children`, each with its own `selected` flag. The root
`selected` field names the primary member, or null for an empty selection.
The cursor can rest on an unselected row. Switching off Multi keeps only
the primary member.

## Scrollbar

Drag the thumb at the right edge. The press keeps its position inside the
thumb and captures motion even outside the tree. Release commits the final
row offset. Escape or pointer cancellation restores the starting offset.
Scrolling leaves selection and cursor alone. The next cursor move reveals
its target. The tree reports the thumb bounds, value, maximum and capture
state under `scrollbar` only when the outline overflows.

```sh
out/gallery tree filetree grab 474 100 move 0 200 release 0 316
out/gallery tree filetree grab 474 100 move 0 316 escape
```

## Timed typeahead

Tap **Jump** or press Ctrl+J. Type a displayed name prefix to jump within
the current outline, wrapping at the end. Repeating an initial cycles
through matches. Longer prefixes try the current row first. Matching ignores
ASCII case. A pause **longer than 1,000 ms** clears the prefix. A miss keeps
both the prefix and the current selection. A hit selects the matching row
alone. Escape and Backspace edit only the prefix in Jump mode. Toggle Jump
off to resume the original filter. The tree reports `typeahead` and `prefix`
while Jump is active.

```sh
out/gallery tree filetree typeahead r at 100 r at 1101 m
out/gallery tree filetree o i l typeahead m a
```

## Model

Compile after the normal gallery foundation through `src/slider.oil`.
The model needs no display or scene setup. For example, inside a function
with the `native` effect, reserve 1,392 cells starting at 41000.

```oil
let b = 41000;
filetree_init(b, 16, 6, true, true);
ensure(filetree_add(b, "app/src/main.oil", 42), "main");
ensure(filetree_folder(b, "assets", true), "icons");
let main_id = filetree_find(b, "app/src/main.oil");
let selected = filetree_reveal(b, main_id, true);
```

`filetree_init(base, capacity, page_rows, compact, dirs_first)` resets one
caller-owned range of `112 + 80 * capacity` cells in 41000..48999.
Use disjoint ranges, 1–98 nodes and at least one row. Capacity includes
every path component, including folders hidden within a compact row.
The first 112 cells hold tree state, traversal scratch and both input
buffers. Insertion stages paths in the last vacant node. Painting and tree
output read the model directly.

- `filetree_add(b, path, data)` inserts a file with a u64 payload. Repeated
  slashes and leading or trailing slashes are ignored. A directory wins a
  file path conflict. Empty paths, duplicate IDs, invalid characters and
  insufficient space return false without partial insertion.
- `filetree_folder(b, path, lazy)` adds an explicit branch. Even an empty
  one can open. When `filetree_pending(b, i)` is true, the app supplies
  children by their full paths. The first successful child insertion marks
  it loaded. Call `filetree_loaded(b, i)` for an empty response. The scene
  supplies fixture data synchronously. The model performs no file I/O.
- `filetree_find(b, canonical_path)` returns the stable handle for a file
  or displayed folder, including collapsed descendants. A compact chain
  uses the last folder's path. Interior segments have no public handle.
  Explicit folders keep their identity when their children arrive.
  Handles last until reinitialization. 512 means absent.
- `filetree_at(b, row)` and `filetree_row(b, i)` map zero-based outline
  rows to handles and back. Hidden rows return 512. `filetree_visible`
  counts the outline, and `filetree_first` gives the viewport start.
  For a valid handle use `filetree_parent`, `filetree_depth`,
  `filetree_data`, `filetree_dir`, `filetree_branch`, `filetree_expanded`
  and `filetree_matched`. Visible rows also have `filetree_position` and
  `filetree_size` among shown siblings. The displayed name occupies cells
  from `filetree_name(b, i)` up to but excluding `filetree_end(b, i)`.
- `filetree_key(b, key, allowed)` and `filetree_click(b, row, allowed)`
  operate on the outline. Use `filetree_expand(b, i, open, allowed)` for
  one branch and `filetree_all(b, open, allowed)` for all. In single mode
  collapsing a selected descendant's ancestor moves selection and cursor up.
  `filetree_cursor`, `filetree_selected` and `filetree_opened` report handles.
- `filetree_set_multi(b, on, allowed)` opts into multiple selection and
  returns the selection count. Use `filetree_toggle_selected(b, i, allowed)`,
  `filetree_select_range(b, i, allowed)` and `filetree_select_visible(b, allowed)`
  for the keyboard actions above. The first two take a visible handle.
  Read `filetree_multi(b)`, `filetree_anchor(b)`, `filetree_is_selected(b, i)`
  and `filetree_selection_count(b)`. Start with `filetree_next_selected(b, 512)`
  and pass each returned handle back until it returns 512.
- `filetree_scrollbar(b, phase, y, height, allowed)` takes a track-relative
  pixel position and returns the first row. Hit-test the horizontal track
  on `down`. Forward `move`, `up` or `cancel` while `filetree_dragging(b)`.
  A missed thumb returns `err(2)` so the host can try a tap. Paint using
  `filetree_thumb_top(b, height)` and `filetree_thumb_height(b, height)`.
- `filetree_set_typeahead(b, on, allowed)` switches the typing mode and
  returns the outline count. Call `filetree_tick(b, ms)` with monotonic
  elapsed milliseconds before input and on idle frames. It returns true
  when the prefix expires. A prefix miss returns `ok(512)`.
- `filetree_filter(b, query, allowed)` matches ASCII substrings without
  regard to case. The filter keeps matching rows and opens their ancestors.
  A matching folder without matching children acts as a leaf. A hidden
  cursor clears while selection survives. New entries join the results
  when the query is reapplied. Use an empty query to restore normal expansion.
- `filetree_reveal(b, i, allowed)` opens ancestors, selects the target and
  scrolls just enough to show it. Under a filter it admits a hidden target
  and its path. Those ancestors stay open when the filter clears.
- Input returns an Oil result with a handle on success, or the outline
  count for filter edits and bulk expansion. Denial returns `err(1)`
  before mutation. A miss or absent target returns `err(2)`. Unsupported
  keys and invalid queries return `err(3)`.

## Reference and limits

The [tests](../tests/filetree.oil) use Rune's
[repository fixture](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/tree.rs)
and [lazy branch cases](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tree/tests.rs).
Nine snapshots of that repository fixture were compared with a local
Rust build of Rune at that revision. Depth, disclosure, display name,
match and cursor markers agreed through filtering, folding, clearing,
expanding all, revealing a filtered-out selection and collapsing its ancestor.

The selection and typeahead cases follow Rune's
[tree state](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/tree.rs)
and [list navigation](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/list_nav.rs).
Ctrl+Space provides a keyboard equivalent of Rune's command-click toggle.

This implementation targets small, left-to-right outlines.
It rebuilds sorted links on insertion, indexes visible rows on changes and
paints only the viewport. Paths and jump prefixes are limited to 63 bytes
and filter queries to 24 bytes of printable ASCII excluding quotes and backslashes.
Sorting compares digit runs by value, folds ASCII case and breaks ties by
exact spelling. The pixel font displays capitals and limited punctuation.
The scrollbar moves by whole rows. Locale collation, modifier-clicks,
drag reordering and animated scrolling are outside this example.
