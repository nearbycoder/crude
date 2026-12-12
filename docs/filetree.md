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
  have null bounds. The scrollbar indicates position.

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
The first 40 cells hold tree state, the next 72 are traversal and path
scratch, and the rest hold the nodes. Painting and tree output read the
model directly.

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
  one branch and `filetree_all(b, open, allowed)` for all. Collapsing a
  selected descendant's ancestor moves both selection and cursor up.
  `filetree_cursor`, `filetree_selected` and `filetree_opened` report handles.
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

This implementation targets small, single-select, left-to-right outlines.
It rebuilds sorted links on insertion, indexes visible rows on changes and
paints only the viewport. Paths are limited to 63 normalized bytes and
queries to 24 bytes of printable ASCII excluding quotes and backslashes.
Sorting compares digit runs by value, folds ASCII case and breaks ties by
exact spelling. The pixel font displays capitals and limited punctuation.
Typing edits the filter. Locale collation, timed type-ahead, multiselection,
drag reordering, scrollbar dragging and animated scrolling are outside this
example.
