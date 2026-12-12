# Virtual scrolling

[Field recordings](../examples/scroll.oil) browses a million synthetic takes.
Only the five or six rows overlapping the viewport are drawn and emitted in
the tree. The take numbers start at one. Indices and pixel offsets start
at zero. There is no audio playback.

Use `up`, `down`, `home`, `end` or tap a row to move focus and reveal it.
Use `pageup`, `pagedown` or tap the track above or below the thumb to move
90% of the viewport height, rounded to the nearest pixel. Paging preserves
logical focus even when it leaves the viewport. The next up or down key resumes
from that index. Try `end pageup tap 138 181` to inspect two clipped rows
and focus take 999993.

## Try the controls

```sh
tools/build-gallery.sh out/gallery
out/gallery tree scroll wheel 110 130 0 -372
out/gallery tree scroll down down down pagedown r
out/gallery tree scroll s pagedown at 120
out/gallery tree scroll s s wheel 110 130 0 -350 at 120
out/gallery tree scroll right at 160 g at 290
out/gallery tree scroll end wheel 110 130 0 7
```

- Each reel holds eight takes. Its heading stays above the rows until the next
  reel pushes it out over 24 pixels. At offset 372, both `headings` are 12
  pixels tall. Tap either heading to focus its first take.
- `c` centers the focused take. `r` does so only if the take is outside the
  clear area between the two 12-pixel edge bands. Both preserve focus and
  clamp at the ends. The second example returns to take 4 at offset 48.
- `s` cycles through free scrolling (default), nearest row and nearby reel.
  After switching modes, paging, a track tap, a wheel burst or thumb release,
  snapping waits 120 ms for further input. A tie goes forward. Reels snap
  within 80 pixels. The examples settle at 240 and 384. Focus requests
  and glides keep their own targets.
- `left` and `right` glide by one reel per press. `g` glides back to the
  focused take. Inspect `motion` and `targetOffset` during the 320 ms
  glide. Wheel input takes over at the displayed offset. `escape` stops a
  glide or pending snap. The four buttons also accept taps.
- The top and bottom fades indicate hidden content independently. Each
  `edgeFade` strength runs from 0 to 15, one step per hidden pixel. The
  last example exposes seven pixels of travel below the viewport.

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
  viewport, and `escape` to cancel a drag. The demo also accepts wheel input.
  Actions return the resulting pixel offset or error 1 for denial, 2 for
  a miss, or 3 for an invalid event. Rejections preserve state.
- `scroll_sticky_offset(b, rows, band)` drives a separate heading viewport
  one band high. `scroll_center(b, i, margin, unless_visible, allowed)`
  preserves focus. Paint `scroll_edge_fade(b, depth, fill)` after the rows.
- For motion, reserve five more cells at `m` and call `scroll_motion_init(m)`.
  Call `scroll_animate(b, m, offset, snap, allowed)` with false for a glide
  or true for a delayed jump to `scroll_snap_offset(b, rows, proximity)`.
  Pass absolute milliseconds to `scroll_tick(b, m, ms)`. Call `scroll_stop(m)`
  after successful direct input. A new glide starts at the displayed offset,
  jumping ahead first if more than two viewport heights remain.

This subset follows Rune's [visible ranges and fades](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/scroll.rs),
[sticky headings](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/virtual_rows/builders.rs),
[snap points](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/scroll/snap.rs)
and [page and reveal requests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/el/tx/scroll.rs).
It uses integer vertical offsets, fixed groups, start-aligned snap points
and cubic ease-out. Retargeting restarts the curve. Variable heights,
overlay insets, spring velocity, momentum and overscan remain outside this subset.
