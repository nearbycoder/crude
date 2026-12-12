# Code editor

The radio example opens with the number `72` selected. Type a new value,
drag across several lines or tap the gutter to jump to a line start.
Undo and Redo in the header operate on the same history as the keyboard.
The bottom bar shows the one-based line and visual column.

```sh
out/gallery tree codeedit tap 108 108 shift+down ctrl+/
out/gallery png codeedit grab 108 108 release 300 135 > selection.png
out/gallery tree codeedit ctrl+a paste 'fn main() {}' left enter
out/gallery tree codeedit ctrl+a paste 'fn main() {}' left enter ctrl+z
```

## Commands

| Input | Effect |
|---|---|
| Arrows, Home, End | Move by character, logical line or line edge. Up and Down retain the preferred visual column across short rows. |
| Shift with arrows, Home or End | Extend the selection from its anchor. |
| Page Up, Page Down | Move by the viewport height. |
| Ctrl+Home, Ctrl+End | Move to a document edge. Add Shift to extend. |
| Ctrl+A | Select all. |
| Tab | Insert to the next stop or indent all touched lines. |
| Shift+Tab or `back` | Remove one leading tab or up to one indent width of spaces. |
| Enter or `press` | Preserve leading whitespace. Add a level after `{`, `(`, `[` or `:`. Split matching pairs around the caret onto separate lines. |
| Ctrl+/ | Toggle `// ` after leading whitespace. |
| Backspace, Delete | Delete the selection or the adjacent byte, including a line break. |
| Ctrl+Z, Ctrl+Y or Ctrl+Shift+Z | Undo or redo. |

Use lowercase chord names in replays. The desktop host determines which
chords it can deliver. The named key `space` inserts one space. A paste,
including a string such as `home`, replaces the selection in one edit.
Adjacent typed characters at a collapsed caret share one undo entry.
Moving, selecting, pasting or issuing a block edit ends the typing group.

A block ending at column zero excludes the last row. The comment command
skips blank lines in a multiline range. If every nonblank line already
starts with `//` after indentation, it removes the slashes and at most one
following space. Otherwise it prefixes every nonblank line. A single blank
line can also be commented. This command is a Crude extension.

## Reusing the Oil model

Build [the module](../src/codeedit.oil) after surface, text, png, ui,
widgets, list and slider. Reserve `codeedit_cells(capacity, depth)`
contiguous cells within 41000 through 48999 for each independent editor.
The count includes the header, a separate staging buffer, source line
starts and a ring of snapshots. Depth zero disables history.

```oil
let init = codeedit_init(41000, 256, 6, 32, 8, 4, "fn main() {}");
match init {
    ok(pos) {
        let moved = codeedit_key(41000, "left", true);
        let split = codeedit_key(41000, "enter", true);
        codeedit_paint(41000, 0, 0, true)
    }
    err(code) { let stopped = fault("invalid editor", code); }
}
```

Initialize before use and keep the reservation private to the model.
Arguments are base, byte capacity, undo depth, columns (1–165), rows
(1–84), indent style and source. Style 1–16 sets the space count. Zero
inserts literal tabs with four-column stops. The initial caret is at EOF.

- `codeedit_select(b, anchor, caret, allowed)`, `codeedit_key(b, key, allowed)`
  and `codeedit_replace(b, value, allowed)` return the new caret on success.
  Denial returns error 1 before mutation. Scene pointer misses return 2.
  Invalid commands, text, capture sequences or capacity failures return 3.
  An oversized edit preserves the source, selection and redo entries.
- `codeedit_length`, `codeedit_byte`, `codeedit_anchor`, `codeedit_caret`,
  `codeedit_lo` and `codeedit_hi` expose the authored bytes and half-open
  selection. `codeedit_write(b)` streams a quoted JSON value.
- `codeedit_lines(b)` includes an empty final line after LF.
  `codeedit_line(b, byte)` and `codeedit_start(b, row)` give zero-based
  source rows and offsets. `codeedit_offset(b, row, byte_column)` clamps
  to the line end. `codeedit_column(b, byte)` expands tabs for display.
  `codeedit_hit(b, row, half_cells)` snaps to the nearest insertion point.
- `codeedit_paint(b, x, y, show_caret)` draws a 48-pixel gutter, a 12-pixel
  inset and 12 × 24 pixel cells. Total width is 60 + 12 × columns.
  The leading visible row and column come from `codeedit_top` and
  `codeedit_left`. The example resolves drag coordinates against the
  viewport at press time. Cancel restores the prior selection and viewport.
  Painting and JSON emission allocate no byte snapshots.

The [scene](../examples/codeedit.oil) holds 512 source bytes and 12 undo
steps. Its accessible group contains the two buttons and a multiline
textbox. The textbox reports byte offsets, the one-based line and visual
column and a viewport of zero-based left, top, width and height in cells.
The scroll indicators follow the caret and are not drag handles.

## Evidence and limits

[Model and scene tests](../tests/codeedit.oil) include examples from
[Rune's editor tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/code_editor/tests.rs).
The optional [comparison](../tests/codeedit-reference.sh) builds Rune's
actual editing helpers and rune-edit in a temporary Cargo project. It
compares text, anchor and caret for all ordered endpoint pairs in ten
small ASCII inputs after four-space Tab, outdent or Enter. All 1,728 cases
matched at d14c951. Run it with Oil, a compatible Rust toolchain and the
Rune checkout. Cargo may need to fetch dependencies.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 tests/codeedit-reference.sh ../rune
```

The comparison covers those operations only. Crude accepts printable
ASCII, LF and tab. The fixed grid has no wrapping, folding, Unicode
shaping, IME, multiple carets or system clipboard. The line-local lexer
colors a small set of Rust keywords, identifiers, numbers, escaped
double-quoted strings, punctuation and line comments. It does not parse
block comments, raw strings or multiline tokens. History, rendering,
pointer input and comment behavior have local tests only.
