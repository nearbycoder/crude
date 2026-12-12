# Rich composer

The [scene](../examples/richtext.oil) opens a five-line draft with the caret
after **attributed**. Bold is active there. Tap either edge of the green
`@review` pill, then use Shift and an arrow to select it as a unit. Drag
across lines to format a larger selection. Cancelling a drag restores the
previous selection and typing style.

```bash
read -ra replay < tests/richtext.replay
out/gallery tree richtext "${replay[@]}"
out/gallery png richtext grab 174 162 release 90 162 > out/mention.png
out/gallery tree richtext ctrl+a paste $'Draft\r\nAsk @ma' tap 291 82 ctrl+z
```

- The first five toolbar buttons toggle bold, italic, underline, strike
  and code. The first three also accept `ctrl+b`, `ctrl+i` and `ctrl+u`.
  A mixed selection gets the style across its whole range. With no
  selection the button changes the style of the next insertion.
- **File** replaces a selection, completes a preceding `@query` up to ASCII
  whitespace or inserts at the caret. The `text.rs` file pill and the
  following ordinary space form one undo step.
- Tap **Wrap** or press `alt+z` to switch from horizontal scrolling to
  35-column soft wrapping. A gutter mark identifies continuation rows.
  Wrapping keeps spaces, prefers breaks after spaces or tabs and around
  pills, and splits long words at grapheme boundaries. It preserves the
  text, marks, selection and undo history.
- Left and Right step by grapheme or pill. Home and End move to the
  current visual row's edges. Up and Down keep the starting column across
  short and empty rows. Add `shift+` to extend. Use `ctrl+home`,
  `ctrl+end`, `ctrl+shift+home`, `ctrl+shift+end` or `ctrl+a` for document
  navigation and selection.
- Type one UTF-8 scalar, `space` or `enter`. Paste replaces the selection
  once and normalizes CRLF to LF. Delete removes the next grapheme.
  Backspace removes a scalar, keeping emoji sequences and CRLF atomic.
  Either removes a selected range or adjacent pill as a unit.
- Undo uses `ctrl+z`. Redo uses `ctrl+y` or `ctrl+shift+z`. Typing runs
  coalesce, with the first character typed into an empty rich editor
  getting its own step. A deletion starts a new run that can include
  subsequent typing. Paste, pill insertion and formatting a selection
  each have their own step. New edits discard redo.

The scene holds 256 UTF-8 bytes and 26 history steps in cells 41000–48826.
Capture occupies 48900–48907. The five-row viewport follows the caret
and stays fixed during a drag. Status numbers count from one. The textbox
tree gives the exact text, ordered selection limits, directional endpoints,
marks and stable pill ids. Byte offsets are zero-based with exclusive ends.
`wrapColumns` is zero when off. `visualRows` counts all rows. `firstLine`,
`firstColumn`, `caretRow` and `caretColumn` use zero-based visual coordinates.

### Try soft wrapping

The first row ends at byte 31, also the start of the second row. Compare
End with tapping the left margin below it. The last example drags backward
and applies italic to bytes 28 through 34 in one undoable step.

```bash
draft=(ctrl+a paste 'alpha bravo charlie delta echo foxtrot golf hotel')
out/gallery tree richtext "${draft[@]}" tap 240 300
out/gallery tree richtext "${draft[@]}" alt+z up left down
out/gallery tree richtext "${draft[@]}" alt+z ctrl+home end
out/gallery tree richtext "${draft[@]}" alt+z tap 42 162
out/gallery tree richtext "${draft[@]}" alt+z grab 90 162 release 378 127 ctrl+i
```

## Model

Compile [the model](../src/richtext.oil) after `surface.oil`, `utf8.oil`,
`grapheme_data.oil` and `grapheme.oil`. Reserve a disjoint caller-owned span
of `richtext_cells(capacity, depth)` cells at base `b`. This includes an
11-cell header, two arrays of `capacity` cells for bytes and attributes,
`capacity + 1` scratch cells and `depth + 1` snapshots of `capacity + 5`
cells. Segmentation and wrapping reuse the scratch space.
Each snapshot packs a byte and its attributes together. It remembers both
the selection after the edit and the selection before the next edit.

Call `richtext_init(b, capacity, depth)` for an empty model. All subsequent
calls require that initialized model with its exclusive storage intact.
Input calls take a final `allowed` boolean. They return `ok(caretByte)`,
`err(1)` for denial, `err(2)` for malformed UTF-8 or a scene miss, and
`err(3)` for unsupported commands, invalid sizes or capacity overflow.
Both raw input and resulting text must fit. Rejected edits preserve
the document, selection and history. Denied input also leaves scratch
untouched.

- Read `richtext_length(b)` bytes from `richtext_bytes(b)`. Inspect
  `richtext_anchor(b)`, `richtext_caret(b)`, `richtext_lo(b)` and
  `richtext_hi(b)`. Use `richtext_select(b, anchor, caret, allowed)`.
  Offsets clamp down to scalar boundaries. A caret inside a pill snaps
  to its nearer edge, with ties going right. Selections expand outwards.
- Use `richtext_key(b, key, allowed)`, `richtext_paste(b, value, allowed)`
  or `richtext_insert_pill(b, id, label, allowed)`. A pill id is an
  application-defined integer from 1 through 4294967295. Control characters
  and Unicode line separators in a label become spaces. An empty label does
  nothing. Read the id at byte `i` with `richtext_pill(b, i)`. Zero means
  ordinary text. `richtext_inside(b, i)` distinguishes continuation bytes
  from the start of each pill, even for adjacent pills with the same id.
- `richtext_toggle(b, bit, allowed)` takes one of 1, 2, 4, 8 or 16 in toolbar
  order. `richtext_marks(b, i)` returns the mask at a byte. `richtext_active(b)`
  returns the intersection over the selection or the caret's typing style.
  Insertion inherits the preceding character's marks except at line start.
  Replacing a selection inherits its first character's marks. Pill identity
  never carries into replacement text.
- `richtext_history(b, redo, allowed)` traverses the snapshot ring.
  `richtext_clear_history(b)` establishes a new baseline after loading a
  draft. `richtext_line(b, byte)`, `richtext_start(b, row)`,
  `richtext_end(b, row)`, `richtext_column(b, byte)` and
  `richtext_hit(b, row, column)` expose the logical line geometry.
- `richtext_set_wrap(b, columns, allowed)` accepts 0 (off, the default)
  through 4194303. Read the width with `richtext_wrap(b)`. An oversized pill
  occupies one row even if wider than the limit. Use `richtext_row(b, byte, true)`,
  `richtext_row_start(b, row, true)` and `richtext_row_end(b, row, true)`
  for visual geometry. A shared byte maps to the following row by default.
  Use `richtext_caret_row(b)` and `richtext_caret_column(b)` for the actual
  caret. Pass the byte from `richtext_row_hit(b, row, column, true)` to
  `richtext_place(b, row, byte, extend, allowed)` to retain the chosen edge.

## Verification and limits

The [Oil tests](../tests/richtext.oil) include fixtures derived from
[Rune's mark tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/tests.rs),
[wrapped movement tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/input_tests.rs)
and [pill tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/rich_tests.rs).

```bash
./oil build src/{surface,text,png,ui,widgets,list,slider,utf8,grapheme_data,grapheme,richtext}.oil \
    examples/richtext.oil tests/richtext.oil -o out/richtext-test
out/richtext-test
OIL="$PWD/oil" python3 tests/richtext_compare.py /path/to/rune-d14c951
```

The optional [comparison](../tests/richtext_compare.py) requires Cargo,
Python 3, the [locked compiler](../README.md#build) and the pinned Rune checkout. It builds temporary
drivers, then compares text bytes, both endpoints and per-byte mark masks
including pill coverage after 1,000 seeded sequences of 30 events. It
exercises horizontal navigation, editing, undo and redo. It does not
compare pill ids, vertical layout, pixels or the entire history.

This is a bounded plain-text paste and inline formatting subset of
[Rune's rich editor](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/examples/rich_editor.rs).
It uses fixed-width left-to-right grapheme columns, LF breaks and simple
word wrapping. Crude's font draws uppercase ASCII and fallback boxes for
unsupported glyphs. There is no shaping, bidi layout, Unicode line breaking, HTML
import/export, block formatting, links, color marks, IME or OS clipboard.
