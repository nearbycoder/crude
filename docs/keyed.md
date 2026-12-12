# Keyed views

In [Herb Garden](../examples/keyed.oil), both beds have a plant named MINT.
Tap the west mint, move it below basil, swap the beds, add a plant and
raise the water level once more.

```sh
out/gallery tree keyed tap 303 125 m s a right
out/gallery png keyed tap 303 125 m s a right > garden.png
```

In this [replay](../tests/keyed.replay), WEST/MINT keeps focus and mount
ID 6. It ends up at the bottom left at level 3. EAST/MINT still has
level 4. The new WEST/SAGE starts at zero. The header counts retained,
new and removed nodes, including the beds, for the last structural edit.

| Input | Effect |
| --- | --- |
| Tab / Back or Down / Up | Cycle through plants in display order |
| Left / Right | Lower or raise water, clamped to 0–5 |
| Tap a plant, Space, Enter or Press | Focus and water it, cycling from 5 to 0 |
| M or Move | Swap with the next plant in this bed, wrapping at the end |
| S or Swap | Exchange whole beds |
| A or Add | Prepend the first missing herb in the focused bed |
| D or Drop | Remove the focused herb |

Each bed holds one to three plants. Dimmed commands have no effect.
Drop followed by Add creates a fresh instance of the reinserted key.
The JSON tree reports paths, mount IDs, water ranges, focus, bounds,
buttons and the most recent reconciliation. Each live node has a
`change` of `mount`, `move` or `keep` and a previous preorder index
`from`. The `unmounted` array reports retired paths, IDs and final values.

## Building a retained tree

[The model](../src/keyed.oil) uses the cell and arithmetic helpers in
[surface.oil](../src/surface.oil). All storage belongs to the caller.

1. Reserve `keyed_cells(cap)` contiguous cells (10 + 123 per node) within
   41000–48999. Call `keyed_init(b, cap)` once per new model. Check for
   success before using base address `b`. Capacity is 1–64 nodes.
2. Call `keyed_begin(b)` for each description. This replaces any unfinished
   draft. Append nodes in preorder with
   `keyed_add(b, depth, key, tag, seed, stop)` or
   `keyed_plain(b, depth, tag, seed, stop)`. Start at depth 0 and increase
   depth by at most one at a time. Multiple roots and empty trees work.
   Each append returns the draft index, starting at 1.
3. Call `keyed_commit(b, rescue, allowed)`. Success returns the new node
   count. A bad append invalidates the whole draft. Start another with
   `keyed_begin`. Denial leaves the draft available. Neither failure
   changes the live tree, focus, mount counter or previous change records.
4. Read `t = keyed_live(b)` and `old = keyed_old(b)` after commit.
   These are read-only views valid until the next successful commit.
   Iterate indices 1 through `cell(t)`. Index 0 means no node or the
   implicit parent of all roots.

Keys are case-sensitive, up to 31 printable ASCII bytes excluding
double quote and backslash. The empty key is explicit. An unkeyed node
uses its zero-based sibling position including any keyed siblings.
An exact match requires the same segment under the same matched parent.
Sibling keys must be unique. A changed ancestor remounts its descendants.
The presentation `tag` and tab-stop flag `stop` refresh on each commit.
A mount initializes one unsigned state cell from `seed`. A match carries
forward the live value at commit time, even after edits during drafting.

| Query | Result |
| --- | --- |
| `keyed_count(t, p)`, `keyed_child(t, p, order)` | Direct child count and child at zero-based ordinal |
| `keyed_find(t, p, key)`, `keyed_matches(t, i, key)` | Direct named child or 0, and exact key test |
| `keyed_parent(t, i)`, `keyed_order(t, i)`, `keyed_depth(t, i)` | Current structure |
| `keyed_value(t, i)`, `keyed_tag(t, i)`, `keyed_stop(t, i)` | Local state, presentation tag and tab eligibility |
| `keyed_id(t, i)`, `keyed_index(t, id)` | Stable mount serial and reverse lookup, 0 on a miss |
| `keyed_path(t, i)` | Write the encoded path to stdout without quotes or a newline |
| `keyed_from(t, i)`, `keyed_to(old, j)` | Previous or new index, 0 for a mount or unmount respectively |
| `keyed_moved(b, i)`, `keyed_kept(t)` | Changed sibling ordinal of a survivor, and total survivors |

For lifecycle handling, visit old nodes with no successor for cleanup
and live nodes with no predecessor for initialization. Both views are in
preorder. IDs increase in mount order and restart on initialization.
A move of a whole group leaves its children's local ordinals unchanged.
Resolve the ID again after reconciliation before targeting an index.

Use `keyed_set(b, i, value, allowed)` for local state and
`keyed_focus(b, i, allowed)` to focus a tab stop or blur with index 0.
`keyed_tab(b, back, allowed)` wraps through eligible nodes.
`keyed_focused(b)` returns the current index. If focus loses its target
and rescue is enabled, the model considers surviving tab stops in the
old document order. In the nearest surviving container it tries the next
stop, the previous stop and then the container itself before moving
outward. With rescue disabled or no survivor, focus clears.

Input errors are 1 for denied permission, 2 for a missing or ineligible
target and 3 for invalid construction or an unknown key. A false
permission flag takes priority over target checks.

## Reference and limits

The [Oil tests](../tests/keyed.oil) cover the explicit empty key from
[Rune element tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/key_tests.rs),
path collisions, preorder and remount behavior from
[mount tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/frame/mount_tests.rs),
state and focus retention after insertion as exercised in
[virtual list tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/virtual_list/anchor_tests.rs),
and [focus rescue and opt-out](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/tests/public_api/focus_no_rescue.rs).

The optional [comparison](../tests/keyed_reference.py) compiles isolated
`node_path` and `rescue` helpers from that checkout using rustc. Run it
from the project root with `OIL` set to the host compiler.

```sh
python3 tests/keyed_reference.py /path/to/rune-d14c951
```

It checks 20 path encodings and all 64 combinations of surviving tab
stops for one nested removal. It does not run the full Rune runtime.
Matching is quadratic in the bounded node count. Crude rejects duplicate
siblings atomically where Rune elements can warn and repair them. The
model exposes synchronous lifecycle records, local serials and scalar
state. It omits handler scheduling, exit animation, portals, roving
groups, visibility rules and Rune's typed application state.
