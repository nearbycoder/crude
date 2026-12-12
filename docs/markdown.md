# Streaming Markdown

[Field log](../examples/markdown.oil) opens with a route, two tasks, a
distance table and a shell command still arriving. Enter or **More** adds
the next chunk. The second closes the code fence and starts a bold phrase.
The third completes the phrase and adds a link. Enter again resets the log.

Use Left and Right or the footer arrows to cycle through occurrences of
“ridge”. Gold marks the active match. Tab and Back switch between tasks.
Space, Press or a tap on a task toggles it. The C key cycles open, active
and done. Try the [replay](../tests/markdown.replay) in the gallery.

Drag in either direction to select text across rows, or use Ctrl+A.
Ctrl+C or **Copy** saves the rendered text to the scene's internal
clipboard. It keeps case, separates rows with LF and cells with tabs,
and skips markup and URLs. Escape clears the selection. Loading a chunk
also clears it. The copied text survives both actions.

Hover a link to see its destination. Press for a dark highlight, then
release on the same link to record activation locally. Moving off the
link or more than four pixels starts a selection instead. Escape during
a drag restores the prior selection. Neither link opens an external page.

```sh
out/gallery tree markdown enter right tap 33 126 tab space
out/gallery tree markdown grab 354 98 move 24 91 release 24 91
out/gallery tree markdown grab 24 91 release 292 119 ctrl+c escape
out/gallery tree markdown enter enter move 248 96 move 248 286
out/gallery tree markdown grab 248 96 escape grab 248 96 release 248 96
out/gallery tree markdown grab 229 210 release 461 210 tap 312 343
out/gallery png markdown enter enter > field-log.png
```

The document tree includes a heading level, task keys based on source
offsets, mixed and checked states, rendered row labels, control bounds,
the active match key and half-open highlight and selection ranges in
source bytes. Inspect `clipboard`, each table row's `alignments` and the
`hovered`, `pressed` and `activated` states on each link.

## Model

Compile [markdown.oil](../src/markdown.oil) after surface, text, png, ui,
widgets, list and slider. Reserve disjoint blocks of `markdown_cells(cap)`
cells in 41000–48999. Capacities from 1 to 1141 bytes take `8 + 7 * cap`
cells. Unsupported capacities return zero. Initialize each document with
`markdown_init(base, cap)` before use. Invalid storage and out-of-range
row indexes fault. Reinitialize to start a new stream.

```oil
let b = 41000;
markdown_init(b, 256);
match markdown_append(b, 0, "# Log\n\nOpen **Set", false, true) {
    ok(offset) {
        let more = markdown_append(b, offset, "tings**", true, true);
    }
    err(code) { let failure = fault("log", code); }
};
let matches = markdown_find(b, "settings", false, true);
markdown_paint_row(b, 1, 24, 64, 448, false)
```

- `markdown_append(b, offset, chunk, finish, allowed)` accepts printable
  ASCII and LF. It validates the entire chunk and requires the current byte
  length as the offset. Success returns the new length. Set `finish` on
  the last chunk, which can be empty. Use `markdown_length`,
  `markdown_finished` and `markdown_byte(b, offset)` to inspect the source.
  Out-of-range byte, style and hit reads return zero.
- The parser resumes after a committed blank line or a complete closing
  fence. It rebuilds the remaining tail, including provisional table headers.
  On the live last line it can show an open span styled and hide a partial
  link destination. Finishing reparses incomplete syntax as literal text.
  A nonempty append or finalization clears search results.
- `markdown_find(b, query, exact, allowed)` returns the number of
  non-overlapping matches. An empty query clears them. Set `exact` to false
  for ASCII case folding. Search joins visible text across inline markers,
  skips destinations and stops at row and cell boundaries. Use
  `markdown_hit(b, offset)` for the one-based match number at a source
  byte, or zero for no hit. One match can cover several disjoint runs.
  `markdown_active(b)` is zero-based and meaningful only when
  `markdown_matches(b)` is positive. Search selects the first match.
  `markdown_next(b, back, allowed)` wraps and returns the new index.
- `markdown_toggle(b, offset, cycle, allowed)` edits a parsed task's
  bracket marker in place, preserving hits. The result and
  `markdown_task(b, offset)` use 0 for open, 1 for active and 2 for done.
  The getter returns 3 for an invalid marker. With `cycle` false, both
  open and active toggle to done, and done reopens.
- Denied actions return `err(1)` before mutation. Error 2 means stale
  offset, closed stream, missing task or no match. Error 3 means unsupported
  input and error 4 means insufficient capacity. Rejections leave state
  intact. Offset checks detect gaps and duplicate nonempty appends. Callers
  manage stream identity and replacement.

Iterate `markdown_rows(b)` with zero-based indexes. Read the half-open
source interval with `markdown_start(b, i)` and `markdown_end(b, i)`.
Prose rows exclude outer spaces. Fenced lines keep them.

| `markdown_kind(b, i)` | Contents | `markdown_meta(b, i)` |
|---|---|---|
| 1 | Prose | 0 |
| 2–7 | ATX heading | 0, level is kind minus 1 |
| 8 | Bullet | 0 |
| 9 | Ordered item | Written number |
| 10 | Task | Opening bracket byte offset |
| 11 | Fenced code line | Opening fence byte offset |
| 12, 13 | Table header, body row | Header column count |

`markdown_style(b, offset)` exposes flags for visible text (1), emphasis
(2), strong (4), code (8), link (16), strike (32), cell separator (64)
and hidden destination (128). Read source bytes with bit 1 set for the
visible text. `markdown_paint_row(b, i, x, y, width, focus)` draws on the
active surface without changing the model. Allow 7 pixels above the glyph
origin, 4 pixels left for task focus, 33 pixels of pitch for a level-one
heading and 28 elsewhere. Table columns share the width equally. Long
lines clip at whole glyphs. The Crude font uppercases letters and draws
boxes for unsupported punctuation.

Use `markdown_alignment(b, i, column)` for the zero-based column's rule.
Values 0–3 mean default (left), explicit left, center and right. The
field log uses `|:---|:---:|---:|` for both header and body.

## Optional reader

Reserve another disjoint `12 + cap` cells in the same workspace and call
`markdown_reader_init(b, r)`. Call `markdown_reader_reset(r)` after a
reparse to clear transient state while keeping the clipboard.

- `markdown_point(b, i, x, width)` takes a row-relative x. Its low 11
  bits give the insertion offset. Divide by 2048 for the link destination
  offset, or zero outside a complete link. Pass that ID to
  `markdown_hover(r, id)`, using zero on exit. Pass the whole point to
  `markdown_pointer(r, phase, point, x, y, allowed)` with viewport coordinates.
- `markdown_select(b, r, anchor, focus, allowed)` accepts source offsets.
  `markdown_low(r)` and `markdown_high(r)` return the ordered endpoints.
  `markdown_reader_row(b, r, i, x, y, width, focus)` paints the interaction
  state over the search results.
- `markdown_copy(b, r, allowed)` returns the copied length or error 2 for
  empty text. Read the snapshot with `markdown_clip_length(r)` and
  `markdown_clip_byte(r, index)`. There is no OS clipboard integration,
  raw Markdown copy mode or keyboard link traversal.

## Reference and limits

[Oil tests](../tests/markdown.oil) adapt Rune's
[streaming fixtures](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/markdown/stream_tests.rs)
and [headless cases](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/markdown/tests.rs).
They compare byte-at-a-time and fresh prefix parses, check denial and
capacity, and inspect replay pixels. With `OIL` set to the host compiler,
`python3 tests/markdown_reference.py /path/to/rune` runs 78 comparisons
against the pinned revision's standalone Rust task and search functions.
The search inputs cover cases where source and visible matches coincide.
The comparison does not execute Rune's parser or renderer.

This subset uses one physical line per row. Inline matching uses simple
delimiter pairs, including single and double backticks, and simple inline
links. Lists are flat. Fences use backticks or tildes. Tables require a
leading pipe on each line and ignore excess body cells. There is no
multiline inline syntax, full CommonMark precedence, Unicode input,
HTML, image loading, syntax highlighting, wrapping or scrolling.
