# Paragraph layout

[The example](../examples/paragraph.oil) reflows a night log. Left and Right
adjust the column by three characters. Down and Up adjust the line limit.
The original replay is `left tap 400 32 down down`. Build the gallery with
`tools/build-gallery.sh out/gallery`, then try these five sequences.

```sh
out/gallery tree paragraph left back
out/gallery tree paragraph down down m
out/gallery tree paragraph left back grab 82 131 move 305 168 release 340 176 shift+left
out/gallery tree paragraph - - tap 136 345
out/gallery tree paragraph left w w
```

1. Tab and Back cycle left, center, right and justified alignment. Tap
   the icon with four equal bars to justify. Spaces expand on soft wraps.
   Hard breaks, clipped rows and paragraph endings keep natural spacing.
2. Press or Enter switches the ellipsis off and on. M switches between
   end and middle dots and enables them. The middle mode keeps a suffix
   from the end of the note when the line limit hides text.
3. Drag in either direction to select. Escape during a drag restores the
   old selection. Tap to set an empty selection, extend it by byte with
   Shift+Left or Shift+Right, select all with Ctrl+A or clear with Escape.
   Reflow preserves the source range, including hidden text.
4. Minus and plus change the gap between rows by two pixels, from 0 to 10.
5. W cycles word wrapping, character wrapping and no wrapping. The last
   mode clips each wide line independently and respects explicit breaks.

The bottom buttons also control gap, wrapping and ellipsis placement.
The tree includes the full note, selection anchor and focus, gap, wrap and
overflow modes. Each visible line reports its prefix and optional suffix
byte ranges, dot count, bounds, clipping and justification. Use `png`
instead of `tree` and redirect the output to inspect a frame.

## Using the pixel font

Call [`paragraph_layout(base, content, w, scale, gap, limit, align, ellipsis)`](../src/paragraph.oil)
to measure and retain a layout. Width and gap are in pixels. Width accepts
0–2048, gap 0–2016, scale 1–16, and alignment 0 (left), 1 (center),
2 (right) or 3 (justify). Reserve `paragraph_cells(len(content), limit)`
consecutive cells starting at `base`. Check `paragraph_fits(base, len(content), limit)`
for capacity within 41000–48999 and keep live layouts disjoint. Invalid
geometry or capacity faults before writing. The layout stores a copy of
the source with tabs converted to single spaces.

```oil
paragraph_layout(42000, "ALPHA BETA\nGAMMA", 118, 2, 6, 3, 1, true);
let h = paragraph_height(42000);
paragraph_paint(42000, 24, 40, ivory())
```

- `paragraph_layout_mode(base, content, w, scale, gap, limit, align, overflow, wrap)`
  accepts overflow 0 (clip), 1 (end dots) or 2 (middle dots) and wrap 0
  (word), 1 (byte) or 2 (none). The original API uses word wrapping.
- `paragraph_span(slots, scale)` gives a natural row width including
  inter-glyph gaps. `paragraph_columns(w, scale)` counts whole glyphs.
- `paragraph_width(base)` gives the widest visible row. Use
  `paragraph_height`, `paragraph_lines` and `paragraph_truncated` with
  the same base. `paragraph_align(base, align)` and `paragraph_set_gap(base, gap)`
  reposition existing rows without breaking text again.
- Pass `(base, line)` with a zero-based visible line index to
  `paragraph_start`, `paragraph_length`, `paragraph_tail_start`,
  `paragraph_tail_length`, `paragraph_dots`, `paragraph_clipped`,
  `paragraph_justified`, `paragraph_left`, `paragraph_top` and
  `paragraph_line_width`. Length counts the prefix only. Pixel widths
  include the suffix and dots. Positions are relative to the paint origin.
- `paragraph_hit(base, x, y)` takes local pixels and returns a source byte
  boundary. Dots snap to the closest visible run. Use
  `paragraph_paint_selection(base, x, y, color, anchor, focus, highlight)`
  to highlight visible source bytes between the two boundaries, excluding
  the higher endpoint and synthetic dots.

LF, CR and CRLF force breaks, including empty and final lines. Empty input
occupies one line. A zero line limit or space for less than one glyph
yields zero rows and sets the truncation flag. Wrapping trims spaces at
line edges and retains internal spaces. Word mode splits oversized words
only when necessary. Ellipses reserve up to three periods. Middle mode
budgets half the remaining columns for a suffix within the last hard line,
falling back to end dots when no suffix fits.

Rune's [justification](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-text/src/layout/justify.rs),
[middle truncation](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-text/src/measure/middle.rs)
and [selection geometry](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-text/src/layout/cursor.rs)
informed these behaviors. Crude uses greedy left-to-right layout, integer
spacing and one pixel-font glyph per byte. Unsupported bytes draw boxes.
It omits total-fit line optimization, Unicode shaping, bidi layout and
clipboard integration.
