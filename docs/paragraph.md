# Paragraph layout

[The example](../examples/paragraph.oil) reflows a night log. Left and Right
adjust the column by three characters. Down and Up adjust the line limit.
Tab and Back cycle left, center and right alignment. Press or Enter toggles
the ellipsis. Tap the alignment icons, minus and plus buttons or switch
for the same actions. Try `left tap 400 32 down down`. The tree keeps the
full note and reports each visible line's byte range, dot count and bounds.

## Using the pixel font

Call [`paragraph_layout(base, content, w, scale, gap, limit, align, ellipsis)`](../src/paragraph.oil)
to measure and retain a layout. Width and the gap between lines are in
pixels. Width accepts 0–2048, gap 0–2016, scale 1–16, and alignment 0
(left), 1 (center) or 2 (right). Reserve `paragraph_cells(len(content), limit)`
consecutive cells starting at `base`. Check `paragraph_fits(base, len(content), limit)`
for capacity within 41000–48999 and keep live layouts disjoint. Invalid
geometry or capacity faults before writing. The layout stores a copy of
the source with tabs converted to single spaces.

```oil
paragraph_layout(42000, "ALPHA BETA\nGAMMA", 118, 2, 6, 3, 1, true);
let h = paragraph_height(42000);
paragraph_paint(42000, 24, 40, ivory())
```

- `paragraph_span(slots, scale)` gives a single row's width, including
  inter-glyph gaps. `paragraph_columns(w, scale)` gives the number of
  whole glyphs that fit.
- `paragraph_width(base)` gives the widest visible row. Use
  `paragraph_height`, `paragraph_lines` and `paragraph_truncated` with
  the same base. `paragraph_align(base, align)` repositions existing rows.
- Pass `(base, line)` with a zero-based visible line index to
  `paragraph_start`, `paragraph_length`, `paragraph_dots`, `paragraph_left`,
  `paragraph_top` and `paragraph_line_width`. Source lengths exclude dots.
  Pixel widths include them. Positions are relative to the paint origin.

LF, CR and CRLF force breaks, including empty and final lines. Empty input
occupies one line. A zero line limit or space for less than one glyph
yields zero rows and sets the truncation flag. Wrapping trims spaces at
line edges, retains internal spaces and splits oversized words only when
necessary. On overflow, `ellipsis = true` reserves up to three periods
on the last visible line, keeping whole words where they fit.

Rune's [line breaking](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-text/src/layout/line_break.rs)
and [line metrics](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-text/src/layout/line_metrics.rs)
inform the wrapping and empty-line behavior. Crude uses greedy left-to-right
layout and one pixel-font glyph per byte. Unsupported bytes draw boxes.
Unicode shaping, bidi layout and justification are outside this module.
