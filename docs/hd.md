# High-resolution drawing

[Open the HiDPI gallery](https://nearbycoder.github.io/crude/?category=HiDPI)
to try ten 992 × 736 interfaces. Each paints 730,112 pixels in Oil.
The original 496 × 368 examples paint 182,528. Use **Full size** for a
one-to-one mapping to CSS pixels, **Fit view** to fit the panel, or
**PNG** to save the current frame at its original resolution.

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

## Run a scene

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
hover and wheel origins use this transform. A standalone X11 window,
headless frame or Wasm canvas keeps the full 992 × 736 surface.

## Build a custom view

Use [surface.oil](../src/surface.oil), [hd_font.oil](../src/hd_font.oil)
and [hd.oil](../src/hd.oil) in that order. Add [png.oil](../src/png.oil)
after the surface for PNG output. This small program needs only those four
files and the Oil compiler.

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
../oil/bootstrap/seeds/oil-linux-x64 build src/{surface,png,hd_font,hd}.oil view.oil -o out/view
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
