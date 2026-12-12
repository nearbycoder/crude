# Downlink

The [example](../examples/ansilog.oil) simulates a receiver streaming ANSI
output. Start at the tail. The next three packets replace the last progress
line in place, then the following packet adds a line. The clock never
advances the feed on its own.

```sh
out/gallery tree ansilog press press press press up tap 230 132
out/gallery png ansilog home press end > downlink.png
```

| Input | Effect |
|---|---|
| Enter, Space, `press`, Add data | Feed one packet |
| Up, Down, Page Up, Page Down | Scroll one line or one screen |
| Home, End, Follow | Jump to the first line or resume following the tail with End or Follow |
| Tap a row | Select that line, or clear selection if already selected |
| Ctrl+A, Select all | Select all currently retained rows |
| Escape | Clear selection |

The tree includes eight visible rows with clean labels, stable keys,
one-based stream numbers, bounds and selection state. The gutter shows
the last four digits of each number. Scrolling up holds the first visible
line in place as data arrives, until eviction removes it. Reaching the
bottom re-enables following.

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
approximations. The example has whole-row selection and caller-buffer copy.
It omits clipboard integration, search, wrapping, rich text shaping and
terminal cursor emulation.
