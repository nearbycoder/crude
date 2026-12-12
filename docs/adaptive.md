# Adaptive layout and Soundcheck

[Soundcheck](../examples/adaptive.oil) is a master-detail mixer. Select
Vocal, Guitar or Room, change its monitor and low-cut switches, and adjust
gain and reverb. Each input has four independent Crude controls. The demo
models mixer settings and does no audio I/O.

## Run and replay

From the Crude root, point `OIL` at the freestanding compiler for the host.
The build needs a new output path.

```sh
export OIL=../oil/bootstrap/seeds/oil-linux-x64
mkdir -p out
"$OIL" build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil \
  src/list.oil src/slider.oil src/adaptive.oil examples/adaptive.oil \
  examples/adaptive_main.oil -o out/adaptive
out/adaptive png > out/adaptive.png
out/adaptive png resize 296 368 2 pagedown tap 200 200 > out/adaptive-small.png
out/adaptive trace 2 tab press tab tab right resize 240 180 tab end resize 496 368
```

The [standalone entry point](../examples/adaptive_main.oil) accepts
`tree`, `paint-tree`, `trace`, `rgb` and `png`. Each argument after the mode is
a key, `tap X Y` or `resize WIDTH HEIGHT`. Coordinates are local to the host
surface. Trace writes newline-delimited JSON, starting with the initial
tree and then one tree per event. The other modes emit only the final
state. Use `paint-tree` to compare state before and after rendering.

| Input | Effect |
|---|---|
| 1, 2, 3 or tap an input | Select that input and show its controls |
| Arrows, Home, End on the input list | Select a neighbor, first or last input |
| Tab, Back | Cycle through the selected input, controls, reset and width button |
| Enter, Space, Press | Enter the detail pane from the list, toggle a switch or activate a button |
| Arrows, Home, End on a slider | Adjust by five or go to the minimum or maximum |
| Tap a slider | Snap its local horizontal position to the value grid |
| Page Up, Page Down or tap the scrollbar | Scroll the detail pane without moving focus |
| W or the width button | Toggle a centered preview up to 296 pixels wide |

The shell uses a sidebar at widths of at least 448 and heights of at least
272. Smaller windows put the input list above the details. The switch row
wraps independently when it has less than 260 pixels inside the pane. The
shell centers its contents up to 760 × 432 and is designed for 240 × 180
or larger. Smaller surfaces are clipped. The width preview preserves the
host dimensions. A real resize uses the new dimensions for the surface.

## Use the layout engine

[The engine](../src/adaptive.oil) depends only on Crude's surface and text
modules. Allocate a nonoverlapping block of `adaptive_cells(capacity, chars)`
cells. The size is `7 + 40 * capacity + chars` for 1–256 nodes and 0–65535
source bytes. The size function returns zero for unsupported capacities.
Initialize the block once. The first group has parent zero. Every other
parent must be a previously declared group in this tree.

```oil
let b = 43000;
adaptive_init(b, 8, 80);
let page = adaptive_column(b, 0, 1, 8, 12);
let header = adaptive_text(b, page, 2, "INPUT SETTINGS", 2, 4);
let actions = adaptive_row(b, page, 3, 6, 0, true);
let a = adaptive_leaf(b, actions, 4, 120, 36, 0);
let c = adaptive_leaf(b, actions, 5, 120, 36, 1);
adaptive_size(a, 120, 36, 1);
adaptive_size(c, 120, 36, 1);
adaptive_layout(b, 0, 0, width(), height());
adaptive_paint_text(header, ivory());
adaptive_panel(a, 0, 0, adaptive_w(a), adaptive_h(a), 6, amber());
adaptive_panel(c, 0, 0, adaptive_w(c), adaptive_h(c), 6, dim())
```

The color helpers in this snippet come from Crude's widgets module.
Call `adaptive_layout` again when the viewport changes. Repaint from the
result. Layout itself draws nothing.

- `adaptive_column(b, parent, key, gap, pad)` and
  `adaptive_row(b, parent, key, gap, pad, wrap)` nest in either order.
  Uniform padding surrounds the contents. Wrapping rows break before
  the first child that would overflow, using the tallest child on each line.
- `adaptive_leaf(b, parent, key, w, h, initial)` defines an interactive
  box with a caller-owned integer value. Use `adaptive_target(p, enabled)`
  to change which nodes accept hits and focus. Text and groups start
  passive. Interactive children take precedence over their parent.
- `adaptive_size(p, w, h, grow)` sets dimensions and the main-axis weight.
  Zero requests automatic sizing. Column children fill the available width
  and single-line rows stretch auto-height groups. A growing item starts
  at its explicit main size or zero. Remaining pixels are shared by weight
  within each line or column. Fixed bases survive overflow. Dimensions,
  spacing, weights and viewport coordinates are unsigned 16-bit values.
- `adaptive_text(b, parent, key, bytes, scale, gap)` copies printable ASCII
  and LF into the block. It measures the widest hard line with Crude's 5×7
  font at scales 1–16. After width allocation, whole words wrap at spaces
  and long words split between glyphs. Hard breaks preserve blank lines.
  A width below one glyph clips that glyph. `adaptive_intrinsic` returns
  the preferred width, `adaptive_measured` the height after wrapping and
  `adaptive_lines` the text line count. These measurements apply to text
  and group contents. Use box dimensions for fixed-size leaves.

### Identity, clipping and picking

Use unique keys in 1–4294967295. A constructor returns a node address that
is valid until the next `adaptive_begin(b)`. For a structural change, call
`adaptive_begin`, declare the next tree and lay it out. Reuse keys to keep
`adaptive_value(p)`, scroll offsets and focus across reorder or reparenting.
Use `adaptive_set(p, value)` to update that value. Rows and columns share
group identity. A change between group, leaf and text starts fresh. Only
the previous generation is retained, so a removed key loses its state.
`adaptive_find(b, key)` returns the current address or zero.

| Query | Coordinates or behavior |
|---|---|
| `adaptive_x/y`, `adaptive_w/h` | Position in the parent's unscrolled box and full size. Root position is in surface coordinates. |
| `adaptive_left/top`, `adaptive_width/height` | Visible rectangle in surface coordinates after intersecting every ancestor. Empty slices have zero width or height. |
| `adaptive_crop_x/y` | Position of the first visible pixel within the full box |
| `adaptive_scroll(b, p, x, y)` | Clamp offsets and update every projected rectangle immediately |
| `adaptive_scroll_x/y`, `adaptive_limit(p, axis)` | Current offset and maximum on axis 0 for x or 1 for y |
| `adaptive_hit(b, x, y)` | Target key or zero. Left and top edges are included, right and bottom excluded. |
| `adaptive_local_x(p, x)`, `adaptive_local_y(p, y)` | Convert a hit to node-local coordinates including the crop |
| `adaptive_focus(b, key, allowed)` | Focus the key and reveal it through all ancestors. Read with `adaptive_focus_key(b)`. |

`adaptive_panel`, `adaptive_letter`, `adaptive_label` and `adaptive_paint_text`
draw in local coordinates using the same visible slice as hit testing.
The engine uses rectangular clipping, integer pixels and a fixed bitmap
font. It does not provide shaping, flex shrink or pointer capture.
Invalid declarations and capacity violations fault. Scene actions return
`err(1)` for denied input, `err(2)` for misses and `err(3)` for unsupported keys.

## Gallery integration and checks

Register `adaptive` in the scene manifest. The standard gallery test library
is sufficient. Link the engine and example, leaving out the standalone
entry point. The six `adaptive_scene_` hooks are `setup`, `key`, `tap`, `tick`,
`paint` and `tree`. Setup resets to 496 × 368. An independent resizable host
can call `adaptive_scene_resize(w, h)` after setup, then paint. The hook
accepts the surface limits of 1–2048 by 1–2016. The fixed gallery can use
W without changing its compositor. Tree bounds refer to the visible slice.
Each node also reports full size and crop. The pane reports scroll and limit.

The example owns cells 41000–41002 for viewport and preview, and
41003–42225 inclusive for a 24-node, 256-byte layout block. These fit inside
the gallery's per-scene allocation. It also uses the standard UI state
in 4–14 and twelve control records in 128–2047. Surface and PNG buffers
use their normal Crude locations. The layout engine has no fixed base.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 python3 tests/adaptive.py
```

Set `QEMU_AARCH64` on x64 to run the ARM64 builds too. If the emulator
requires a separate library directory, set `LD_LIBRARY_PATH` for that run.
[Oil checks](../tests/adaptive.oil) cover exact fits, nested crops, focus,
key reuse, capacity and permission failures. [The test driver](../tests/adaptive.py)
checks event traces, breakpoint geometry, five RGB24 snapshot hashes,
scroll translation and cross-target output. [The gallery replay](../tests/adaptive.replay)
selects Guitar, changes monitor and gain, switches width, scrolls and
taps the relocated slider. These are Crude regression checks. No direct
pixel comparison against Rune is claimed.
