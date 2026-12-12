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
out/gallery tree codeedit ctrl+a paste 'foo.bar_baz qux' ctrl+shift+left ctrl+shift+left
out/gallery tree codeedit ctrl+a paste 'foo.bar_baz qux' ctrl+home ctrl+delete ctrl+z
out/gallery tree codeedit ctrl+f paste power f3 shift+f3
out/gallery png codeedit ctrl+f p o w e r f3 > find.png
out/gallery tree codeedit ctrl+a paste 'fn main() { call("}"); }' 'ctrl+shift+]'
```

## Commands

| Input | Effect |
|---|---|
| Arrows, Home, End | Move by character, logical line or line edge. Up and Down retain the preferred visual column across short rows. |
| Shift with arrows, Home or End | Extend the selection from its anchor. |
| Page Up, Page Down | Move by the viewport height. |
| Ctrl+Home, Ctrl+End | Move to a document edge. Add Shift to extend. |
| Ctrl+Left, Ctrl+Right | Move one word or collapse a selection toward that edge. Add Shift to move the caret while keeping the anchor. |
| Ctrl+Backspace, Ctrl+Delete | Remove the selection or delete to the previous or next word stop. Each change is one undo step. |
| Ctrl+F | Open Find with the selection or the last query. Type or paste to replace the query. |
| F3, Shift+F3 | Select the next or previous match, wrapping at either end. With Find closed, use the selection or last query. |
| Ctrl+], Ctrl+Shift+] | Jump to the matching delimiter or select the pair and its contents in the direction of the jump. |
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

### Words and pairs

Word movement follows Rune's Linux conventions. In `foo.bar_baz qux`,
Ctrl+Right from the start visits offsets 3, 4, 12 and 15. A punctuation
run such as `//` is one stop. Apostrophes in contractions and decimal
points between digits stay inside a word. Forward motion skips following
spaces and tabs when more text follows on the same line. A trailing gap
and the LF are separate forward steps. A backward step can cross LF but
stops at the start of an indented line.

With a collapsed caret, mint underlines mark paired `()`, `[]` and `{}`.
The editor prefers the delimiter under the caret and then tries the one
immediately before it. Without a pair the jump leaves the caret in place.
The matching pass skips `//` and non-nested `/* … */` comments, single
and double quotes and backtick strings, including backslash escapes.
It recognizes common Rust lifetime prefixes such as `&'a` and `<'a`.
It has no full Rust grammar or raw string support.

### Find

The bottom bar becomes a focused search box. Ctrl+A selects the query.
Typing and paste append when the query is unselected. Backspace or
Delete removes the selected query or the last byte. Enter (also `press`)
and Shift+Enter step forward and back. Escape returns to the source with
the current selection intact. Clicking the source also closes Find.
Search leaves the undo and redo stacks intact.

Matches are literal, ASCII case-insensitive and non-overlapping, including
tabs and line breaks. The query may be as long as the editor capacity.
The bar shows its last 20 bytes, the active number and total, and `WRAP`
after crossing an edge. Empty and absent matches show 0/0. The active
match has a brighter background. Both axes scroll to show its range when
it fits, keeping the caret visible for longer matches.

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
- While `codeedit_finding(b)` is true, `codeedit_replace` supplies paste to
  Find and `codeedit_select` returns focus to the source. Read the query
  through `codeedit_query_length` and `codeedit_query_byte`. Use
  `codeedit_matches(b)`, `codeedit_active(b)`, `codeedit_wrapped(b)` and
  `codeedit_match_id(b, byte)` for the result count, current number, wrap
  flag and match at a byte. Match numbers start at one, with zero for none.
- `codeedit_delimiter(b)` returns the nearby delimiter offset.
  `codeedit_mate(b, byte)` returns the partner offset. Both use
  `codeedit_length(b)` for no match.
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
While Find is open, a `searchbox` reports the full query in `value`, its
selection, `matches`, `active` and `wrapped`. The source textbox retains
the result range and reports `focused: false`.
The scroll indicators follow the caret and are not drag handles.

## Evidence and limits

[Model and scene tests](../tests/codeedit.oil) include examples from
[Rune's editor tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/code_editor/tests.rs).
The optional [comparison](../tests/codeedit-reference.sh) builds Rune's
actual editing, search and bracket helpers in a temporary Cargo project.
At d14c951 the following checks matched.

- 11,763 text, anchor and caret comparisons cover all ordered endpoint
  pairs in 14 ASCII inputs after four-space Tab, outdent, Enter and six
  Linux word movement, selection and deletion chords.
- 157 queries compare counts and every source byte's match number against
  [Fold::find](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/search.rs).
- 77 caret positions compare the pair offsets from
  [find_matching_bracket](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/code_editor/brackets.rs).

Run it with Oil, a compatible Rust toolchain and the Rune checkout.
Cargo may need to fetch dependencies.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 tests/codeedit-reference.sh ../rune
```

Rune scans for a single delimiter type and skips some quoted literals.
Crude uses a mixed stack, discards unmatched opens on a mismatched closer
and also ignores comments. Those extensions, the jump and selection
chords, Find controls, wrap, scrolling and painting have local tests.

Crude accepts printable ASCII, LF and tab. The fixed grid has no wrapping,
folding, Unicode shaping, IME, multiple carets or system clipboard.
The separate, line-local syntax lexer
colors a small set of Rust keywords, identifiers, numbers, escaped
double-quoted strings, punctuation and line comments. It does not parse
block comments, raw strings or multiline tokens. History, pointer input
and comment toggling have local tests only.
