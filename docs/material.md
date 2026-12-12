# Material lab

[Open the live lab](https://nearbycoder.github.io/crude/#material) and switch
between **WebGPU**, **WebGL 2** and **Oil · Software** in the Renderer menu.
The same example runs headless or in the gallery's Linux window.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree material right tap 175 312 at 400 press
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
255. `material_card` and `material_bar` paint into the current surface.
Supply a phase in 0–1023, flow in 0–30, and style in 0–11. Set the final
argument to false for resolved RGB. The example uses cells 41000–41006
for state and 41100–41355 for the ramp.

For a GPU pass, Oil emits local coordinates and bevel depth with bit 24
set for covered pixels. [The web host](../site/renderer.mjs) uploads
this mask with the ordinary UI pixels and an extra row of ramp colours.
The fragment shader evaluates the material and fetches its final colour.
Host and shader use unsigned integer math and matching phase inputs.
The marked intermediate surface must be resolved before export.

The [Oil test](../tests/material.oil) checks state, cancellation and mask
reconstruction. The [browser test](../tests/pages-browser.mjs) compares
readback on every finish and both shapes to the software renderer.

The [Rune FX catalog](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-fx)
inspired these studies. They use Crude's own formulas, colours, shapes
and controls. Gloss approximates glossy plastic, Dots uses a halftone
screen, and Fluted shades ribs without refracting a scene behind them.
The lab has no arbitrary path mask, physically based environment map,
native Apple Metal backend or pixel-equivalence claim against Rune.
