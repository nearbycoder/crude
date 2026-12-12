# Trail Log

[The sidebar model](../src/sidebar.oil) owns route identity, display order,
section disclosure, keyboard selection, pane state, a rename draft and pointer
capture. [Trail Log](../examples/sidebar.oil) binds those operations to a
496 × 368 hiking journal. Each page uses illustrative distances, climbs and
an Oil-drawn landscape. Moving or renaming a route keeps its page attached.

## Try it in the gallery

```sh
out/gallery tree sidebar b e
out/gallery png sidebar ctrl+shift+b peek > peek.png
out/gallery tree sidebar tap 72 133 alt+j ctrl+r paste 'Sea Pass' enter
out/gallery tree sidebar grab 170 135 move 170 167 release 170 167
out/gallery tree sidebar ctrl+r paste 'Draft' escape
```

- **Navigate** with Up and Down, Home and End, or tap a row. Selection
  follows focus and stops at the ends. Type a prefix to jump. Repeating an
  initial cycles matches. A pause longer than one second resets the prefix.
  Enter or Space presses the selection. Tab and Back cycle through the
  list as one stop, the sidebar toggle and the right-hand toolbar action.
- **Fold a section** by tapping its counted header or using Ctrl+1 or
  Ctrl+2. The selected page stays open. If its row is hidden, the list
  has focus and Enter reveals the row. Arrows skip hidden rows and headers.
- **Hide or show** the pane with Ctrl+Shift+B or the top left toggle.
  While hidden, press Peek or send `peek` to overlay the full-width page.
  Escape or a tap on the uncovered page dismisses it. The toggle docks it.
- **Rename** with Ctrl+R, Rename or the scripted key `f2`. The field opens
  with its contents selected. Use Ctrl+A, arrows, Home, End, Shift selection,
  Backspace and Delete. Paste replaces the selection in one edit. Enter or
  Save commits. Escape cancels. Tapping elsewhere also cancels. The
  original page title remains until commit. Blank submissions and edits
  beyond 11 printable ASCII bytes are rejected. Case is preserved in JSON.
  Crude's pixel font draws capitals and substitutes boxes for unsupported
  punctuation.
- **Reorder** within a section with Alt+J / Alt+K or scripted
  `alt+down` / `alt+up`. Drag a six-dot handle at x = 160–183. A vertical
  move of four pixels lifts a row. Each 32 pixels crosses a slot. Moving
  horizontally more than 80 pixels from the press cancels the destination
  until re-entry. Release commits a move and selects the moved route.
  Escape or pointer cancellation leaves the original order and selection.

## Model contract

Build after `surface`, `text`, `png`, `ui`, `widgets`, `list`, `slider`
and [editor](../src/editor.oil). Allocate `sidebar_slots(cap)` contiguous
cells in 41000..48999. Capacity counts headers and rows, from 1 to 128.
Instances need disjoint storage. No snapshot allocation is needed to
rename, paint or write a tree.

```oil
sidebar_init(41000, 3, 26, true, 80);
sidebar_add(41000, "Places", true);
sidebar_add(41000, "Home", false);
sidebar_add(41000, "Desktop", false)
```

Start each section with a header. IDs are zero-based insertion indices.
The first row is selected automatically. A slot is a display index
including headers and folded rows. Headers keep their slots. Use
`sidebar_id(base, slot)` and `sidebar_slot(base, id)` to convert.
`sidebar_label(base, id)` addresses a read-only editor value. The
`sidebar_group`, `sidebar_open`, `sidebar_selected`, `sidebar_editing`
and `sidebar_mode` queries expose grouping, expansion and state. Mode
0 is hidden, 1 docked and 2 peeking. The sentinel 512 means no item.

- Send `sidebar_tick(base, ms)` increasing absolute times and
  `sidebar_key(base, key, allowed)` for keyboard events.
  `sidebar_select` and `sidebar_disclose` take stable IDs.
  `sidebar_pane` accepts `toggle`, `peek` and `dismiss`.
- `sidebar_rename` accepts `begin`, `commit` and `cancel`.
  `sidebar_text` inserts text into the active draft.
- `sidebar_move` takes source and destination slots.
  `sidebar_press(base, slot, x, y, allowed)` begins capture.
  `sidebar_drag(base, phase, x, y, allowed)` takes `move`, `up` and
  `cancel`. Read `sidebar_from`, `sidebar_lifted`, `sidebar_target`
  and `sidebar_shifted(base, slot, top)` for a preview. Pitch is row
  height plus gap, at least 1. Pass true for HalfRow (truncate toward
  zero), false for Nearest (ties away from zero) and a horizontal margin
  in pixels. The gallery adapter samples a coalesced release as movement
  when needed. The model alone requires a move to lift.
- Event results use error 1 for denial, 2 for a miss and 3 for invalid
  input or incompatible interaction state. Handle `err(2)` on pointer
  down by routing to tap. Success carries a row ID, 512 for no activation
  or a caret position during editing.

## Verification and scope

```sh
d=$(mktemp -d)
"$OIL" build src/{surface,text,png,ui,widgets,list,slider,editor,sidebar}.oil \
    examples/sidebar.oil tests/sidebar.oil -o "$d/test"
"$d/test"
tests/sidebar-reference.sh /path/to/rune
```

[The optional comparison](../tests/sidebar-reference.sh) compiles the
reference checkout's Rust `Grip` and `Reorder` directly with rustc. At
[Rune d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/shell)
it checks lift state, target and all three row positions for 4,830
single-move samples. It covers both landing rules, each source slot,
dx = −81, −80, 0, 80, 81 and dy = −80 through 80 at pitch 26.
[Oil tests](../tests/sidebar.oil) cover multi-event gestures, disclosure,
permission checks, rename, navigation and rendering.

The example uses two fixed, fully visible groups and immediate transitions.
Peek opens explicitly because the scene receives captured motion only.
Scrolling, sticky headers, virtualization, hover delays, resize grips,
animated springs and Rune's arbitrary child views are outside this increment.
The comparison covers integer reorder behavior only.
