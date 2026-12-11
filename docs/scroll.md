# Virtual scrolling

[Field recordings](../examples/scroll.oil) browses a million synthetic takes.
Only the five or six rows overlapping the viewport are drawn and emitted in
the tree. The take numbers start at one. Indices and pixel offsets start
at zero. There is no audio playback.

Use `up`, `down`, `home`, `end` or tap a row to move focus and reveal it.
Use `pageup`, `pagedown` or tap the track above or below the thumb to move
90% of the viewport height, rounded to the nearest pixel. Paging preserves
logical focus even when it leaves the viewport. The next arrow key resumes
from that index. Try `end pageup tap 138 181` to inspect two clipped rows
and focus take 999993.

## Using the viewport

Call [`scroll_init(b, x, y, w, h, pitch, count)`](../src/scroll.oil) after
creating a surface. Reserve ten consecutive cells for each viewport within
41000–48999. Bounds must fit the surface, with width above 16 and height
at least 24. The rightmost 16 pixels are reserved for the scrollbar.
Choose a fixed pitch from 1 through `h` and a count from 0 through 4294967295.
Initialization resets offset and focus to zero. An empty list has no focus.

- Read `scroll_offset(b)`, `scroll_limit(b)` and `scroll_focus(b)` in constant time.
  Loop over the half-open range from `scroll_first(b, whole)` to
  `scroll_end(b, whole)`. Pass false for overlapping rows or true for fully
  visible rows. Empty ranges are `[0, 0)`.
- Use `scroll_rect`, `scroll_letter` and `scroll_text` with content-local
  coordinates. Row `i` begins at `times(i, pitch)`. These helpers clip to
  the content area. Use `scroll_y(b, y)` for a clipped screen edge and
  `scroll_bar(b, rail, thumb)` for the proportional indicator.
- `scroll_seek(b, pixels, allowed)` and `scroll_page(b, down, allowed)` clamp
  to the scroll limits. `scroll_into_view(b, i, allowed)` moves just enough
  to show a row. `scroll_reveal(b, i, allowed)` also focuses it.
- Route input to `scroll_key(b, key, allowed)` or
  `scroll_pointer(b, phase, x, y, allowed)`. Alongside `tap`, the module
  supports `grab` on the thumb, captured `move` and `release` outside the
  viewport, and `escape` to cancel a drag. The demo routes taps and keys.
  Actions return the resulting pixel offset or error 1 for denial, 2 for
  a miss, or 3 for an invalid event. Rejections preserve state.

This subset follows Rune's [visible ranges](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/scroll.rs)
and [page and reveal requests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/tx/scroll.rs).
It uses exact integer edges, immediate vertical scrolling and index-based
focus. Variable heights, sticky insets, fractional tolerance, momentum and
overscan are outside this implementation.
