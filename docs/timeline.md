# Night Shift

Edit a six-track sequence at 24 fps. Each waveform is a deterministic
illustration. The two dotted gold guides mark frames 36 and 60. The red
playhead shows the time in hours, minutes, seconds and frames.

```sh
out/gallery tree timeline tap 228 165 d e right down +
out/gallery png timeline grab 230 115 move 237 115 > trim.png
out/gallery tree timeline grab 230 115 release 237 115
out/gallery tree timeline c c
```

The second command previews a trim of the Voice clip to frame 36.
The last two commands commit the same edit. Drag a clip body to move it
or change tracks. Drag an edge to trim. A bright guide shows the snap
target, and the lower right shows the effective frame delta. Red indicates
a rejected edit. Move back into a valid range before releasing to commit.

| Input | Action |
|---|---|
| Tap or drag the ruler | Seek or scrub |
| Left / Right, Home / End | Seek one frame, jump to zero or to the last clip end or marker |
| `shiftleft` / `shiftright` in replay | Seek ten frames |
| Drag empty space | Pan both axes |
| Page Up / Page Down, Up / Down | Pan half a screen horizontally or 48 pixels vertically |
| + / - / 0 | Zoom around the center or fit horizontally |
| Tab / Back | Select the next or previous clip in insertion order and reveal its start |
| A / D, W / X | Move the selected clip one frame or one track |
| Q / E, Z / C | Move the start or end one frame earlier or later |
| S / R | Toggle snapping or ripple trims on this track |
| Escape | Cancel capture, or clear selection when idle |

Use lowercase letters in replays. The one-frame edit keys bypass snapping.
Ripple trims shift clips starting at or after the original end. Trimming
the head in ripple mode changes the source in point while keeping the
timeline start fixed. A failed edit leaves all committed clips intact.

## Oil API

Build [the model](../src/timeline.oil) after surface, text, png, ui, widgets,
list and slider. [The example](../examples/timeline.oil) owns cells
41000 through 41255. The model has no global scratch or per-frame allocation.

```oil
let b = 41000;
ensure(timeline_init(b, 200, 2, 1, 384, 96, 24), "timeline");
let voice = timeline_add_track(b, 48, 0);
let keys = timeline_add_track(b, 48, 0);
let c = timeline_add_clip(b, 0, 6, 28, 24, 240, 3, false);
ensure(c != 0 && timeline_marker(b, 36), "clip and marker");
timeline_zoom(b, 40000, 0);
timeline_begin(b, 3, c, 0, 0);
timeline_preview(b, timeline_px(7), false, 0, false);
ensure(timeline_end(c) == 34 && timeline_end(timeline_view(b, c)) == 36, "preview");
timeline_finish(b, false);
ensure(timeline_end(c) == 36, "commit")
```

- `timeline_init(base, cells, tracks, markers, width, height, fps)` reserves
  track and marker capacities. Allocate 32 + 3 per track + 1 per marker
  + 11 per clip in the scene workspace 41000..48999. Width and height
  describe lanes alone, up to 2048 × 2016. FPS is an integer from 1 to
  240. Failed initialization returns false and writes nothing.
- `timeline_add_track(b, height, flags)` uses at least 16 px. Flag 1 locks
  a track and flag 2 permits overlap. `timeline_add_clip(b, trackIndex,
  start, duration, sourceIn, sourceLength, minDuration, locked)` accepts
  zero for unbounded source length. Starts and exclusive ends are whole
  frames. Keep initial clips disjoint on tracks without the overlap flag.
  The frame and source endpoint limit is 100,000,000.
- Additions return stable record addresses or zero on failure. Look up by
  zero-based insertion index with `timeline_track` and `timeline_clip`.
  `timeline_count` counts clips. Read `timeline_start(c)`, `timeline_end(c)`,
  and `timeline_get(c, 3)` for source in. `cell(c)` is the track address.
  Only pass handles from the current model. `timeline_visible(b, c)`
  includes boundary frames and tracks.
- `timeline_scroll(b, offset, y)` sets a horizontal offset in ten-thousandths
  of a pixel and a vertical offset in whole pixels. `timeline_zoom(b, scale,
  anchorX)` sets an absolute scale in the same horizontal units per frame
  (500 to 1200000). It preserves the frame at lane-local pixel anchorX
  until clamped. `timeline_frame` rounds to a frame and `timeline_x` clips
  to the viewport. Use `timeline_major`, `timeline_minor`, `timeline_first`
  and `timeline_ticks` as in the ruler painter. The two-pixel overscan and
  512-tick bound apply to the grid too.
- `timeline_hit(b, x, y)` takes lane-local pixels. Zero means no clip.
  Divide by four for the handle and take the remainder for the part.
  Part 1 moves, 2 trims the start, 3 trims the end. Handles reach up to
  six pixels or one third of the width. Clips under six pixels have
  only a body. Later clips win within two pixels of their edges.
- `timeline_settings(b, snapPixels, grid, ripple)` accepts 0 through 2048
  for the threshold. Zero disables snapping. The default is 10 with grid
  enabled. Ripple 0 is off, 1 affects this track and 2 affects all unlocked
  tracks. Both moving edges compete before rounding. Ties prefer playhead,
  then marker, another clip edge and finally a visible major tick.
- `timeline_pointer(b, phase, x, y, originX, originY, bypass, allowed)`
  receives absolute pixels with the origin at the ruler's upper left.
  The ruler is 28 px high. Send `tap` or `down` followed by `move` samples
  and `up` or `cancel`. Bypass disables snapping for that sample.
  `timeline_key(b, key, allowed)` uses the same editing logic. Errors
  1, 2 and 3 mean denied, missed and invalid input respectively.
- For a programmatic edit use `timeline_begin(b, part, clip, 0, 0)`,
  then `timeline_preview(b, distance, left, trackIndex, bypass)` with
  absolute travel from the press in ten-thousandths of a pixel. Read the
  provisional record with `timeline_view(b, clip)`. Use `timeline_finish(b,
  cancel)` to cancel or commit. Invalid edits are handled input. Read
  `timeline_get(b, 24)` for rejection codes 0 through 6 in order of
  none, locked clip, locked track, frame range, minimum duration,
  source range and overlap. The tree exposes this as `rejection`.
  Phase 0 is idle, 1 through 3 are clip parts, 4 scrubs and 5 pans.

## Evidence and limits

[Focused tests](../tests/timeline.oil) exercise Rune's 120-clip sequence,
snap ties, source and duration checks, ripple scopes, cross-track moves,
cancellation, denied input and actual rendered pixels. The optional
[comparison](../tests/timeline-reference.sh) uses Rust 2024 and a local
[Rune checkout at d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/timeline).

```sh
tests/timeline-reference.sh /path/to/rune
```

The comparison compiles Rune's math, types and transaction files with a
stand-in for the unused color type. It checks ruler strides, first tick and
tick count at nine scales, plus 7,587 previews with grid snapping disabled.
Compared fields include raw and snapped deltas, validity, nonnegative clip
coordinates, duration, source in and the next clip's start. This samples
the Rust logic independently of its window and renderer.

The Oil model uses fixed-point scales, integer pointer pixels, one selected
clip and append-only records. Invalid negative preview fields display zero.
It checks new collisions and assumes valid initial intervals. It scans
the clip array and can make quadratic comparisons for all-track ripples.
The gallery samples the release coordinate and restores prior selection on
cancel. It has no live modifier, pinch or hover events, application validator,
transaction callbacks, audio playback or GPU layer. The extra edit keys,
waveforms and layout are specific to Crude.
