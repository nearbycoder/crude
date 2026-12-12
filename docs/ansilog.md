# Downlink

The [example](../examples/ansilog.oil) simulates a receiver streaming ANSI
output. Start at the tail. The next three packets replace the last progress
line in place, then the following packet adds a line. The clock never
advances the feed on its own.

```sh
out/gallery tree ansilog press press press press up tap 230 132
out/gallery tree ansilog ctrl+f c A r x backspace paste RiEr
out/gallery tree ansilog ctrl+f paste warn shift+f3 f3 shift+f3
out/gallery tree ansilog ctrl+f paste 'Rn  f' tap 100 180 ctrl+c
out/gallery png ansilog ctrl+f paste 'Rn  f' > downlink.png
out/gallery tree ansilog ctrl+a ctrl+c escape press press press press
out/gallery tree ansilog wheel 200 150 0 52 press press press press wheel 200 150 0 -90 press
```

| Input | Effect |
|---|---|
| Add data, `add` | Feed one packet, even during search |
| Enter, Space, `press` | Feed one packet when Find is closed |
| Ctrl+F, Find, or `/` from the log | Start an empty incremental search |
| Type, paste, Space, Backspace | Append text or remove the last Unicode scalar |
| Enter, F3, down chevron | Go to the next occurrence, wrapping to the first |
| Shift+F3, up chevron | Go to the previous occurrence, wrapping to the last |
| Up, Down, Page Up, Page Down | Scroll one line or one screen |
| Wheel over the log | Scroll with partial motion carried between events, 26 pixels per row |
| Tap the tail status or use Ctrl+L | Hold the current view or resume following |
| Home, End, Follow | Jump to the first line or resume following the tail with End or Follow |
| Tap a row | Select that line, or clear selection if already selected |
| Ctrl+A, Select all | Select all currently retained rows |
| Ctrl+C, Copy | Save a plain-text snapshot of the selected rows, including offscreen rows |
| Escape | Close Find first, otherwise clear selection. The X also closes Find on the web. |

The tree includes eight visible rows with clean labels, stable keys,
one-based stream numbers, bounds and selection state. The gutter shows
the last four digits of each number. Scrolling up holds the first visible
line in place as data arrives, until eviction removes it. Reaching the
bottom re-enables following.

Find searches all retained lines as you type. It shows the first hit after
each edit. Gold marks the current occurrence and blue marks the others.
The two spaces in `Rn  f` span the boundary from the colored WARN tag to
FRAME. The tree reports one-based match ordinals and half-open UTF-8 byte
ranges. Zero means no active hit. New packets refresh counts and preserve
the active position if it survives, without scrolling back to it.

Copy stores up to 1,183 bytes for this visit. The Copy button shows the
byte count and exposes the text as `clipboard` in the tree. It omits the
gutter and control sequences. Deselection, eviction and failed copies leave
the snapshot intact. The scene reserves 1,024 cells for pending escapes
to fit the clipboard and Find within the gallery's 8,000 cells.

## Embed a log

Build [the module](../src/ansilog.oil) after the usual gallery libraries.
The module uses Crude's surface and pixel font. It needs no additional
Oil libraries. Give each instance a disjoint cell range outside any active
surface. For example, this fragment uses 7,650 cells at 41000, an 18-cell
palette at 48700 and a separate copy destination at 48800.

```oil
let b = 41000;
ansilog_init(b, 32, 36, 4096, 8);
ansilog_palette(48700);
ansilog_escape(b, "[1;32mPASS");
ansilog_escape(b, "[0m receiver\r");
ansilog_push(b, "\n");
ansilog_finish(b);
ansilog_paint_line(48700, ansilog_line(b, 0), 24, 68, 32);
let copied = ansilog_plain_text(b, 48800, 200);
```

- `ansilog_slots(lines, bytes_per_line, escape_bytes)` returns the required
  cells, or zero for invalid sizes. Allocate `34 + escape_bytes + lines *
  (2 + 3 * bytes_per_line)`. The header includes decoder scratch. The
  byte limit and viewport row count must be positive, the escape budget at
  least two. A zero line capacity counts and drops every line.
- `ansilog_init(base, lines, bytes_per_line, escape_bytes, viewport_rows)`
  starts with overwrite and follow enabled. Accessors require an initialized
  model and valid indices. `ansilog_set_max_lines(base, n)` immediately
  drops excess lines and can grow back to the original capacity.
  `ansilog_clear(base)` resets stream, parser, selection and scroll state,
  retaining limits and overwrite policy.
- Feed chunks with `ansilog_push(base, bytes)`. Use
  `ansilog_push_byte(base, value)` for arbitrary bytes including zero.
  `ansilog_escape(base, body)` prepends one ESC byte. Parsing is linear
  in incoming bytes, including handling split UTF-8, CSI, OSC, DCS, SOS,
  PM and APC sequences. `ansilog_pending(base)` counts pending escape
  and UTF-8 bytes. `ansilog_finish(base)` replaces incomplete UTF-8 with
  U+FFFD and flushes unfinished escapes as printable text. Overflow of
  the escape budget also flushes literal text. Complete control strings
  and unsupported CSI commands are stripped.
- LF and CRLF close lines without creating a phantom final row. Bare CR
  defers erasure until text arrives. CSI 2K clears the open line, and
  CSI K or 0K does so after CR. Disable both with
  `ansilog_set_overwrite_cr(base, false)`. A trailing CR alone preserves
  the line. `ansilog_trailing(base)` reports a final newline.
- Use `ansilog_count`, `ansilog_total` and `ansilog_evicted` with the base.
  Retained indices start at zero. The stream sequence is evicted count
  plus index. `ansilog_scroll_to(base, index)` clamps to the viewport.
  Read `ansilog_top`, `ansilog_bottom` and `ansilog_following` with the base.
  `ansilog_follow(base, on)` can pause even at the tail. Give
  `ansilog_wheel(base, slot, dy)` one cleared wheel cell and a gallery
  wheel delta. Positive deltas move toward earlier lines.
- `ansilog_line(base, index)` returns a ring record address. Its first cell
  holds byte length and the second indicates truncation. Reacquire after
  mutation. Each line keeps the longest complete UTF-8 prefix that fits.
  Parsing continues after truncation, and overwriting clears the flag.
  `ansilog_at(line, byte_offset)` returns a byte record address. Read the
  byte with `cell(address)` and pass the address to `ansilog_fg`,
  `ansilog_bg`, `ansilog_underline` and `ansilog_attributes`.
  `ansilog_run_end(line, start)` returns the exclusive byte end of an
  equal-style span, including unstyled gaps.
- `ansilog_select(base, first, last)` selects inclusive rows in either
  direction. Eviction clips selection to surviving stream numbers.
  `ansilog_selected(base, index)` queries it and `ansilog_deselect(base)`
  clears it. `ansilog_copy(base, out, size)` copies selected text.
  `ansilog_slice_lines(base, first, start, last, end, out, size)` copies a
  half-open byte range across rows, rounding offsets down to scalar boundaries.
  Both join rows with LF. `ansilog_plain_text(base, out, size)` also includes
  the final LF when present. Output uses one cell per byte, with no terminator.
  Success carries byte count. Error 2 means missing selection or invalid row
  order/index, and 3 means reversed byte range or bad destination. Errors
  leave the destination intact.
- `ansilog_clip(base, dest, capacity)` wraps selection copy with a length
  cell at `dest`. Reserve `1 + capacity` disjoint cells.

## Embed Find

Reserve `ansilog_find_slots(base)` separate cells at `q`. Call
`ansilog_find_init(base, q)` to initialize or clear the query.
`ansilog_find_edit(base, q, value, backspace)` optionally removes the last
scalar, then appends the entire single-line UTF-8 edit. It returns the
hit count or error 3 for invalid input or exceeding the per-line byte
limit (36 in the scene). Matches are non-overlapping within a line.
Use `ansilog_find_step(base, q, previous)` to navigate. After a batch of
stream changes call `ansilog_rescan(base, q, 0)` to refresh the marks.

The first six cells at `q` hold query byte length, hit count, active
ordinal, stream number, start and exclusive end. The query bytes follow.
Use `ansilog_paint_matches` with the same arguments as `ansilog_paint_line`
plus `ansilog_marks(base, q, row)` and the active ordinal. Mark storage
uses one cell per possible line byte. Search rescans retained text on
edits and navigation, so it suits bounded histories.

## Color and rendering

Colors use 0 for inherited values, index + 1 for 16/256-color SGR, and
257 + packed RGB for truecolor. Both semicolon and colon forms work.
The attribute bits in ascending order represent bold, dim, italic, single
underline, double underline, inverse, hidden, strike and overline. SGR 58
and 59 control underline ink. Active style carries across chunks and lines
until changed or cleared with `ansilog_reset_style(base)`.

`ansilog_palette(p)` initializes 16 editable dark-theme RGB slots followed by
default foreground and background. Extended colors use the xterm cube and
grayscale ramp. `ansilog_paint_line(p, line, x, y, columns)` paints 12 × 21
pixel cells on a prefilled surface, clipping to whole columns. The example
renders only the visible rows. Paint and tree output allocate no strings.

The [Rune reference](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/ansi_log)
informed the parser and [tests](../tests/ansilog.oil). Crude uses fixed
line storage and its uppercase bitmap font. Unsupported glyphs use a box,
tabs occupy one blank cell, and each Unicode scalar occupies one column.
Copy preserves the decoded text, including hidden text. Dim ink blends
62 percent foreground in RGB byte space. Bold and italic use bitmap
approximations. Find folds ASCII and Latin-1 case and common precomposed
Latin-1 accents. Other scalars match exactly. Rune has broader Unicode
folding. Selection covers whole rows and the clipboard stays internal.
The example omits wrapping, rich text shaping and terminal cursor emulation.
