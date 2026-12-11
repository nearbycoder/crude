# Variable-height virtual lists

[Build history](../examples/virtuallist.oil) indexes one million runs in
48,428,568 pixels. At startup eight rows intersect the 336-pixel viewport,
including a partial row at the bottom. The tree contains 21 rows with the
default overscan. The renderer draws the visible eight.

In the [gallery](gallery.md), `virtuallist` uses the same painter and model
with 2,000 records in 224 vertical pixels. Tap a row or press Enter to pick
it. Use F to filter failed builds, R to reverse order, arrows to move and
Page Up or Page Down to jump. This version fits beside a loaded bitmap.
The [standalone driver](../examples/history.oil) uses the larger allocation
described here.

## Run the example

From the Crude root on Linux x64, choose a new binary path.

```sh
mkdir -p out
oil=../oil/bootstrap/seeds/oil-linux-x64
"$oil" build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/virtuallist.oil examples/virtuallist.oil examples/history.oil -o out/virtuallist
out/virtuallist tree center 500000
out/virtuallist tree go 5 enter failed all reverse reveal 5
out/virtuallist png end up enter up > out/history.png
out/virtuallist rgb scroll 17 > out/history.rgb
OIL="$oil" tests/virtuallist.sh
```

Use the ARM64 seed on Linux ARM64. On x64, set `QEMU_AARCH64` to a
user-mode emulator to run the [checks](../tests/virtuallist.sh) on both
targets. The two frame modes produce 560 × 480 pixels. RGB is top-first
RGB24. The JSON tree gives zero-based, half-open `visible` and `window`
ranges. Each child has a list-relative `top`, a height and a numeric key.

| Input | Effect |
| --- | --- |
| `up`, `down`, `home`, `end` | Move focus and reveal the target. Stop at either end. |
| `pageup`, `pagedown` | Page by the actual row heights, keeping one row of context when possible. |
| `enter` | Select the focused run. Repeating the action keeps it selected. |
| `go KEY` | Move focus to a run and reveal it. |
| `reveal KEY`, `center KEY` | Scroll just enough to reveal a run or center it. Both preserve focus and selection. |
| `scroll PX`, `overscan PERCENT` | Set the absolute pixel offset or the extra viewport percentage on each side. |
| `failed`, `all`, `reverse` | Filter to failed runs, remove the filter or reverse the current order. |

Keys are run IDs from 1 through 1,000,000. In the second tree command,
run 5 stays selected while hidden by the filter. Once restored and
reversed, it appears at index 999,995. A request for a missing or hidden
key fails before writing any output.

## Embed the model

Compile [surface.oil](../src/surface.oil) for its arithmetic and cell
helpers, then [virtuallist.oil](../src/virtuallist.oil) before the caller.
The list needs no surface initialization or control nodes. Reserve
`vlist_cells(capacity)` consecutive Oil cells starting at `b`, disjoint
from other state and the largest pixel buffer the application will use.

```oil
fn main() -> unit needs { native, stdout } {
    let b = 2000;
    vlist_init(b, 3, 40, 4);
    vlist_add(b, 75, 16);
    vlist_add(b, 10, 28);
    vlist_add(b, 42, 32);
    vlist_finish(b);
    match vlist_scroll_to(b, 42, false) {
        ok(i) { print(vlist_offset(b)) }
        err(code) { let ignored = fault("missing row", code); }
    }
}
```

This prints 44. Row 42 occupies pixels 52 through 83 and the list ends
at 84, with no trailing gap.

- `vlist_init(b, capacity, viewport, gap)` starts the first build.
  Call `vlist_add(b, key, height)` in display order, then `vlist_finish(b)`.
  Supply unique unsigned 32-bit keys, positive unsigned 32-bit heights,
  and unsigned 32-bit viewport and gap sizes. Invalid construction,
  out-of-range row access and exceeding capacity are fatal.
- Start each replacement with `vlist_begin(b)`, then add and finish again.
  Supply the current heights on each build. The first surviving visible
  key retains its viewport position within scroll limits. If none survive,
  the old offset is clamped. Focus follows its key or falls back to the
  old index clamped to the new bounds.
- `vlist_focus(b)` returns an index. `vlist_selected(b)` returns a key,
  initially `vlist_none()` (4,294,967,296). A hidden selection returns
  when its key reappears. Use `vlist_clear_selection(b)` to forget it.
  `vlist_index(b, key)` and `vlist_hit(b, viewport_y)` return
  `vlist_count(b)` on misses, including gaps. Empty lists have focus 0.
- `vlist_scroll(b, px)` and `vlist_resize(b, viewport)` clamp the offset.
  `vlist_overscan(b, percent)` defaults to 200 and caps at 800.
  Read `vlist_visible_start/end` for painting and `vlist_window_start/end`
  for preloading. Both ranges are empty for a zero-height viewport. For
  an efficient walk, compute `vlist_top(b, first)` once and advance by
  `vlist_height(b, i) + vlist_gap(b)` for each successive row.
- `vlist_scroll_to(b, key, center)`, `vlist_focus_key(b, key, allowed)`,
  `vlist_select(b, key)`, `vlist_key(b, name, allowed)` and
  `vlist_measure(b, key, height)` return the row index on success.
  Error 1 denies input, 2 signals a miss and 3 rejects an unknown action
  or invalid replacement height. Measuring above the first visible row
  adjusts the offset by the height change.

Each list uses `17 + 3 * capacity + floor(capacity / 2)` words. The
standalone example uses cells 399998 and 399999 for filter and order,
then [400000, 3900017) for the model. Its surface ends at 334336
exclusive. Only the example chooses those addresses.

A packed key and height, a Fenwick tree and a linear-probing key table
make a full build linear in capacity on average. Lookup by key is
constant time on average. A height edit or offset search takes logarithmic
time in row count. Window traversal adds work proportional to the rows
in the window. The list keeps metadata for every row. Labels and pixels
are generated on demand.

## Rune comparison

The [model tests](../tests/virtuallist.oil) carry over observable cases
from [Crude's pinned Rune revision](rune.md).

| Reference | Crude check |
| --- | --- |
| [Window and gaps](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/virtual_list/tests.rs) | 100 rows of height 20 with gap 7 occupy 2,693 pixels. Offset 21 lies before row 1. |
| [Overscan](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/virtual_list/overscan_tests.rs) | For visible rows [200, 210), two viewports on each side give [180, 230), half a viewport gives [195, 215), and zero gives [200, 210). |
| [Large offsets](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/virtual_list/precision_tests.rs) | One-pixel steps beyond 2²⁴ advance one row at a time through a 64-row tail. |
| [Key replacement](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/virtual_list/rekey_tests.rs) | Filtering out the leading visible rows anchors the first survivor. |
| [Minimal reveal](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/scroll/edge.rs) and [centering](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/scroll/reveal.rs) | A tall row covering both edges stays put on reveal. Centering aligns its top. |
| [List navigation](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/list_nav.rs) | A 192-pixel page of 28-pixel rows moves five rows. A 300-pixel page moves nine. |

Crude implements the vertical, whole-pixel, single-selection subset.
It computes the full requested overscan immediately. Rune also supports
fractional geometry, string paths, automatic measurement, animated
scrolling and spreading offscreen work across frames. The comparisons
use Rune source and expected cases. Pixel checks compare Crude targets.
