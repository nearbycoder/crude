# High-resolution drawing

[Open the gallery](https://nearbycoder.github.io/crude/) to try all 80
examples. **Full size** maps one output pixel to one CSS pixel. **Fit view**
fits the panel, and **PNG** saves the current frame at full resolution.

| Examples | Layout and input | Rendered frame |
|---|---|---|
| 67 compact gallery scenes and [Playback](https://nearbycoder.github.io/crude/#slider) | 496 × 368 | 992 × 736 |
| [Settings console](https://nearbycoder.github.io/crude/#console) | 744 × 480 | 1488 × 960 |
| [Single-selection list](https://nearbycoder.github.io/crude/#list) | 480 × 384 | 960 × 768 |
| [Ten showcases](https://nearbycoder.github.io/crude/?category=Showcases) | 992 × 736 | 992 × 736 |

## Run a scene

On Linux, from the repository root, build once and replay the same input in each
output mode. This example removes a die from the tray.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery png2x button tap 300 280 > out/tray.png
out/gallery rgb2x button tap 300 280 > out/tray.rgb
out/gallery tree button tap 300 280
out/gallery png2x gallery > out/browser.png
```

The original `png` and `rgb` modes retain each layout's dimensions and
pixel font where applicable. The [desktop gallery](gallery.md#desktop)
offers `window2x` alongside `window`. Use `window` for live inspection.
Existing flag-based snapshots, traces and strips keep their original scale.

## Standalone examples

Use [build-hd.sh](../tools/build-hd.sh) with an example name and a new
output path. It defaults to the current host. The optional third argument
selects [a target](oil.md#choose-a-compiler) of `macos-arm64`, `linux-x64` or `linux-arm64`.
The build uses the [locked compiler](oil.md) by default. The resulting
program uses its usual commands.

```sh
tools/build-hd.sh slider out/playback-hd
out/playback-hd png grab 155 126 release 215 600 > out/playback-hd.png
tools/build-hd.sh history out/history-hd
out/history-hd png end > out/last-build.png
```

The other names are `console`, `list`, `studio`, `adaptive`, `grapheme` and
`window`. The last one builds the [Linux X11 desktop client](../README.md#linux-window).
Studio renders at 992 × 824 and the standalone history at 1120 × 960.
The adaptive and Playback clients accept sizes in logical units.

## How 2× rendering works

[The build helper](../tools/density.sh) gives the small surface, text and
PNG implementations internal names, then the build links the
[2× painter](../src/density.oil) and Fira Sans outlines. Applications that
compile the small sources directly keep their original dependency set.

The painter fits each label into its existing box. Individual characters
keep the original cell pitch for carets and selections. It computes coverage
for each physical sample of glyphs, rounded panels and circles. The path
and antialiased vector examples scan the denser grid. Layer copies in the
transition, navigation and swipe examples retain the physical samples.
Bitmap images, pixel art and direct logical RGB writes keep their source
detail. Each such write fills a 2 × 2 block.

Logical dimensions remain in cells 0 and 1. Cells 125–127 hold the output
mode, physical stride and end of the logical RGB buffer. The 2× frame
uses four packed RGB words per logical pixel in Oil's separate pixel arena.
For layer work, `raster_scale()` returns the sample count per axis and
`raster_read(base, offset)` and `raster_write(base, offset, ink)` address
physical samples relative to a logical layer base. The screen base is
65536. In standalone 2× builds, keep cells [4180000, 4193000) clear for
glyph work. The fixed gallery uses [983000, 996000) to leave space for
imported images.

## Showcases

These ten designs already use full-resolution coordinates. Both gallery
output modes render the same 992 × 736 frame.

| Demo | Try it | Model and controls |
|---|---|---|
| [Music player](https://nearbycoder.github.io/crude/#library) | Drag a song up the queue, scrub the timeline, then press F. | [Afterglow](library.md) |
| [Lighting store](https://nearbycoder.github.io/crude/#store) | Change the finish, turn on the lamp and edit the bag. | [Forma](store.md) |
| [Streaming overview](https://nearbycoder.github.io/crude/#analytics) | Drag the handles below the plot to compare periods. | [Analytics](analytics.md) |
| [Desktop preferences](https://nearbycoder.github.io/crude/#preferences) | Change the accent and typography in the desktop preview. | [Preferences](preferences.md) |
| [Mixing console](https://nearbycoder.github.io/crude/#mixdesk) | Pan a channel, solo a track and pull down a fader. | [Mixdesk](mixdesk.md) |
| [Coastal stays](https://nearbycoder.github.io/crude/#booking) | Pick dates across two months and change the guest count. | [Booking](booking.md) |
| [Postbox](https://nearbycoder.github.io/crude/#inbox) | Star, archive and restore messages. | [Inbox](inbox.md) |
| [Studio board](https://nearbycoder.github.io/crude/#board) | Drag a card into a different lane to reassign it. | [Board](board.md) |
| [Liquid metal](https://nearbycoder.github.io/crude/#material) | Choose Gold, drag Flow to 23 and pause the reflections. | [Material lab](material.md) |
| [Week planner](https://nearbycoder.github.io/crude/#planner) | Drag a meeting to another day or resolve a conflict. | [Studio Week](planner.md) |

These are local examples. Playback and meters are simulated, mail and
purchases stay in memory and no booking or payment is sent anywhere.
Each has five additional walkthroughs with a matching gallery command.

### Preview coordinates

Use the [gallery build](gallery.md) and the same inputs in the terminal
or the browser. To try the three finishes in the shop, open the first
frame, then compare it with the second.

```sh
out/gallery png store > out/lamp.png
out/gallery png store tap 648 376 > out/olive.png
out/gallery tree store tap 648 376
out/gallery tree gallery s t o r e tap 596 276
```

Standalone input and accessibility trees use physical scene pixels.
The 800 × 512 gallery shell draws its 496 × 368 preview at (272, 88).
Each output color channel is the rounded mean of a 2 × 2 source block.
The preview group publishes `"scale":0.5`. Subtract the origin and double
both coordinates to map window input to the scene. Taps, drag capture,
hover and wheel origins use this transform. The 1600 × 1024 browser
places the full 992 × 736 preview at physical pixel (544, 176). Both
browser sizes accept the same command-line events.

## Build a custom view

Use [surface.oil](../src/surface.oil), [hd_font.oil](../src/hd_font.oil)
and [hd.oil](../src/hd.oil) in that order. Add [png.oil](../src/png.oil)
after the surface for PNG output. This small program needs only those four
files and the [locked compiler](../README.md#build).

```oil
fn main() -> unit needs { native, stdout } {
    surface(992, 736, rgb(242, 244, 249));
    let ink = rgb(28, 36, 56);
    hd_panel(144, 250, 704, 236, 36, rgb(255, 255, 255));
    hd_circle(236, 368, 40, rgb(31, 144, 111));
    hd_line(218, 368, 232, 382, 6, rgb(255, 255, 255));
    hd_line(232, 382, 255, 354, 6, rgb(255, 255, 255));
    hd_text(308, 315, "Upload complete", 46, true, ink);
    hd_text(308, 380, "All six tracks are ready.", 28, false, ink);
    png()
}
```

```sh
./oil build src/{surface,png,hd_font,hd}.oil view.oil -o out/view
out/view > out/view.png
```

- `hd_text(x, y, text, size, bold, ink)` places the top of the em box at
  `y`, with a baseline near `y + 0.8 × size`. Use integer sizes from 1 to
  80 pixels. The two weights are regular and semibold. `hd_number` takes a
  u64 in place of the string. `hd_measure(text, size, bold)` returns the
  rounded advance in pixels. Positioning accumulates in thousandths of a
  pixel to keep the whole label aligned.
- Glyphs cover printable ASCII. Unsupported bytes map to a question mark.
  There is no shaping, kerning, font fallback or bidirectional layout.
  Four vertical samples per scanline and horizontal coverage in 64ths
  of a pixel smooth the outline. Drawing uses no new byte snapshots.
- `hd_panel(x, y, w, h, radius, ink)`, `hd_circle(cx, cy, radius, ink)`
  and `hd_line(x1, y1, x2, y2, thickness, ink)` clip to the surface.
  Lines have round caps. Coordinates are unsigned. Line endpoints may
  reach 8192, line thickness and circle radius 4096. `hd_blend(fg, bg, a)`
  mixes the encoded RGB channels with opacity 0 through 255.
- Reserve cells `[983000, 996000)` for text and number rendering.
  This leaves room for at most 917,464 surface pixels while using text.
  The native shell's temporary preview ends at cell 982527. An imported
  gallery bitmap starts at 1000000 and survives scene switches.

## Reproduce the outlines

The committed outline tables derive from the regular and semibold Fira
Sans fonts under the [SIL Open Font License 1.1](hd-LICENSE.txt). The
renderer needs no system fonts. For regeneration only, install fontTools
4.69.1 and supply the original TTF directory. The [generator](../tools/hd_font.py)
checks both file hashes and subdivides quadratic curves until the midpoint
error is at most three units per thousand of an em.

```sh
python3 tools/hd_font.py /usr/share/fonts/TTF > out/hd_font.oil
cmp src/hd_font.oil out/hd_font.oil
```
