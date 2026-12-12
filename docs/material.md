# Material lab

[Open the live lab](https://nearbycoder.github.io/crude/#material) and switch
between **WebGPU**, **WebGL 2** and **Oil · Software** in the Renderer menu.
The same example runs headless or in the gallery's Linux window.
Choose **Liquid gold** under Walkthrough and press Replay to set Flow
to 23 on the gold bars. The canvas and PNG export are both 992 × 736.
The [HiDPI renderer](hd.md) draws the type and controls at that size.

Standalone taps, drags and tree bounds use the new physical pixels.
Double both coordinates in scripts written for the 496 × 368 lab. The
embedded gallery preview still takes input at its original size.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree material right tap 350 624 at 400 press
out/gallery png material right tap 680 628 at 400 > gold.png
out/gallery png material s pagedown at 1250 > grain.png
out/gallery --scene material --frames 12 --fps 6 --cols 4 --strip metal.png
```

| Control | Action |
|---|---|
| Left and Right | Cycle through twelve finishes |
| Page Up, Page Down or the page button | Switch between banks of six |
| S or the shape button | Switch between three beveled bars and a card |
| Up, Down or drag Flow | Change the ripple strength from 0 to 30. A zero value freezes the phase. |
| Enter or the playback button | Pause or resume without catching up on hidden time |
| Escape during a drag | Restore the initial flow |

The first bank contains Chrome, Gold, Gloss, Mesh, Dots and Fluted.
The second contains Grain, Dither, Cells, Waves, Swirl and Lava. Cells
uses the nearest of four moving sites on a repeating tile. Lava combines
four inverse-square fields. The metallic finishes sample a studio light
ramp with a bent face and rolled edges. The phase advances every eight
milliseconds and loops after 8.192 seconds.

## How it renders

[The Oil library](../src/material.oil) accepts a caller-supplied 256-cell
colour ramp. Fill it with `material_ramp(style, i)` for indices 0 through
255. `material_hd_card` and `material_hd_bar` draw the 2× shapes.
They take the same arguments as the original `material_card` and
`material_bar`, with the origin in physical pixels. Supply a phase in
0–1023, flow in 0–30, and style in 0–11. Set the final argument to false
for resolved RGB. The example uses cells 41000–41006 for state and
41100–41355 for the ramp, plus the [text scratch space](hd.md).

The lab samples each pixel at its center, keeping sixteenths of a
logical pixel through the waves. At the silhouette, Oil blends the
material into the background according to the fraction covered.

For a GPU pass, the 2× functions encode fully covered pixels as
`2^24 + row * 2^22 + u * 2^10 + bevel`. The row is a physical offset
from the top of the shape. The horizontal coordinate uses sixteenths,
and the bevel uses quarters. The original 1× functions retain their
three-byte mask with bit 24 set. The [web host](../site/renderer.mjs)
uses the 2× format, uploading the mask alongside the UI pixels and
an extra row of ramp colours. The fragment shader evaluates the same
integer lighting equations as Oil, then fetches the final colour.
Resolve the mask before exporting the frame.

The [Oil test](../tests/material.oil) checks state, cancellation and mask
reconstruction. The [browser test](../tests/pages-browser.mjs) compares
readback on every finish and both shapes to the software renderer.

The [Rune FX catalog](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-fx)
inspired these studies. They use Crude's own formulas, colours, shapes
and controls. Gloss approximates glossy plastic, Dots uses a halftone
screen, and Fluted shades ribs without refracting a scene behind them.
The lab has no arbitrary path mask, physically based environment map,
native Apple Metal backend or pixel-equivalence claim against Rune.
