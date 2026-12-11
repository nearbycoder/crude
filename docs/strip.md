# Frame strips

Capture motion as a single PNG using a deterministic virtual clock.
[Gallery](gallery.md) uses the same scene and event handlers for a strip
and a single snapshot. No display, video encoder or wall clock is needed.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery --scene motion --frames 8 --fps 2 --cols 2 \
    --crop 24,70,448,168 --strip out/ride.png
out/gallery --scene motion --script examples/motion.json --start 0.5 \
    --frames 24 --fps 12 --every 3 --cols 4 --strip out/scripted.png
```

The first command captures the cable car from 0 through 3.5 seconds.
The second samples eight frames of a replay, starting at 0.5 seconds.
Use `--strip -` for stdout or give a new file path. Output opens after
the script has been processed and the tiles have been captured.

| Flag | Behavior |
|---|---|
| `--frames N` | Required timeline length from 1 to 9,999 frames |
| `--fps N` | Whole frames per second from 1 to 1,000, default 60 |
| `--start S` | Seconds since scene setup, rounded to the nearest frame, default 0 |
| `--every K` | Capture frames 0, K, 2K and so on relative to the starting frame, default 1 |
| `--cols C` | Maximum tiles in a row, default 10 |
| `--crop X,Y,W,H` | One integer pixel rectangle inside the viewport, default full frame |

Use positive values up to 9,999 for K and C. Each timestamp is rounded to
the nearest millisecond from its absolute frame number. Rounding ties go
forward. Events before the first sample still run. All events at a sample
time apply before painting, including characters from timed text. The
cutoff is the last timeline frame, even when sampling skips it. Use
`--at` for a single snapshot. It cannot be combined with a strip.

Crude follows [Rune's sampling](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/tooling/headless/frame.rs)
and [row-major strip layout](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/tooling/strip.rs)
at scale 1. Four gray pixels separate tiles. Unused positions in the last
row are gray. Repeated crops, element-key crops, partial-frame rates,
video, and multiple simultaneous output modes remain open.

[The strip module](../src/strip.oil) takes nine caller-owned metadata cells
and uses Oil's independent packed pixel storage. Initialize with
`strip_init(base, x, y, width, height, count, columns)`, call
`strip_capture(base)` once for each painted surface, then `strip_png(base)`.
Only one strip may use the pixel storage at a time. The composed image
including padding must fit 16,777,216 pixels, with width at most 21,844
for a stored PNG scanline. These are output limits. [Image import](image.md)
uses a smaller scratch allocation.

[Regression tests](../tests/strip.py) unpack the files, check PNG CRCs,
compare every tile with separately sampled RGB and verify gutter pixels,
rejection of invalid ranges and identical bytes across both Linux targets.
