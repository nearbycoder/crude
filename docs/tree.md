# Tree navigation

The [file browser](../examples/tree.oil) models the single-selection behavior of
[Rune's Tree](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tree.rs)
and [headless tree state](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/tree.rs).
Try `tap 56 234 right right right press` to expand Assets, enter Icons
and open Luna. The header and amber dot track the last activated leaf.
The example uses in-memory names and performs no filesystem operations.

| Input | Result |
| --- | --- |
| `up`, `down` | Select the preceding or following visible row without wrapping |
| `home`, `end`, `pageup`, `pagedown` | Jump to either end or by one viewport |
| `right` | Expand the branch or select its first child |
| `left` | Collapse the branch or select its parent |
| `enter`, `space`, `press` | Toggle the branch or activate the leaf |
| Tap a row | Select it and toggle it if it has children |

## Using the [module](../src/tree.oil)

After creating a surface, call `tree_init(base, capacity, x, y, width, rows)`.
Reserve `11 + 40 * capacity` cells entirely within 41000–48999. Use 1–199
nodes and a viewport at least 108 pixels wide with 32 pixels per row.
Append items in preorder with `tree_add(base, depth, label, expanded)`.
Start at depth zero and increase depth by at most one per item. Parents
become branches as children arrive. IDs are zero-based insertion indices.

Use `tree_can_add(base, depth, label)` to check capacity, depth and label
before construction. Labels take 1–32 printable ASCII bytes excluding
double quotes and backslashes. Each needs `90 + depth * 24 + length * 12`
pixels of width. Crude's limited font still applies.

Pass `base` first and a permission boolean last to `tree_key` (key name),
`tree_tap` (x, y) or `tree_reveal` (ID). Reveal expands ancestors and
selects the target. Success returns the selected ID. Errors 1 (denied),
2 (miss or empty tree) and 3 (unknown key) preserve state.

Query `tree_selected`, `tree_opened`, `tree_parent`, `tree_children` and
`tree_expanded` by ID where applicable. `tree_visible` counts reachable
rows, `tree_first` gives the scroll offset and `tree_at` and `tree_row`
map between visible row numbers and IDs. Missing IDs or rows use 512.

`tree_paint(base)` draws only the viewport. `tree_dump(base, label)`
writes a JSON tree with an active descendant and a flat list of reachable
tree items. Parent IDs, one-based levels and sibling positions describe
the hierarchy. Only branches expose expansion. Offscreen rows have null
bounds. Collapsed descendants retain their open flags and are omitted.
This subset lacks filtering, lazy loading, multi-selection and typeahead.
