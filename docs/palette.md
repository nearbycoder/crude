# Tone Lab

[The palette module](../src/palette.oil) builds semantic colors from three
opaque sRGB values. [The example](../examples/palette.oil) shows the four
layers, the original accent, three text samples and four status badges.

```sh
out/gallery tree palette
out/gallery png palette right tab left tap 452 108 > out/sand.png
```

Tab and Down advance through appearance, neutrals and accent. Back and Up
reverse. Left and Right wrap within a group. Press, Space and Enter advance
the selected option. Home and End jump to the endpoints. Tap any option
to select it and move focus. The [replay](../tests/palette.replay) changes
dark slate with mint to light sand with iris.

Each text sample shows its lower contrast ratio against the page and L01,
truncated to tenths. The tree gives hundredths in `contrastHundredths`,
slots 0 through 14 in `rgb`, radio choices with bounds, and status colors.
The badges use shapes and labels as well as hue. The scene owns cells
41000 through 41031 and resets them on entry.

## Using a palette

Compile the module after [surface.oil](../src/surface.oil). Allocate
`palette_slots()` consecutive cells (28) within 41000 through 48999 for
each independent palette. Derivation uses local arithmetic and no shared
scratch storage. The caller can rebuild a palette in place.

```oil
match palette_from(42000, rgb(232,228,220), 0, rgb(216,20,20)) {
    ok(p) {
        surface(240, 80, palette_token(p, "page"));
        let fill = palette_token(p, "layer_01");
        panel(8, 8, 224, 64, 8, fill);
        let ink = palette_legible(palette_token(p, "text_accent"), fill, 450);
        text(24, 32, "REVIEW", 2, ink)
    }
    err(code) { let stopped = fault("invalid palette", code); }
}
```

- `palette_from(base, bg, fg, accent)` returns `ok(base)`. Invalid storage
  or a seed above 16777215 returns `err(3)` before writing. The default
  focus ring is blue. Pass the accent, foreground or another RGB value
  as the fifth argument to `palette_from_focus` to override it.
- `palette_dark(base)` is true when foreground luminance exceeds background
  luminance. Equal luminance selects the light rules.
- `palette_token(base, name)` accepts the direct color field names from
  [Rune's Palette](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tokens/kit.rs).
  It returns RGB24, compositing overlays over the page. Use
  `palette_over(base, name, fill)` for another backdrop. Overlay names are
  `border_muted`, `border_base`, `border_strong`, `hover`, `surface_hover`,
  `pressed`, `contrast_hover`, `contrast_pressed`, `submit_highlight`,
  `submit_hover`, `scrim` and `depth_bottom`. `palette_opacity(base, name)`
  returns their authored percentages. Blending rounds in sRGB.
- `palette_state(base, role, part)` takes success (0), warning (1),
  danger (2) or info (3). Parts are background (0), foreground and icon
  (1) or border (2). Unknown token names and out-of-range indices fault.
- `palette_color(base, slot)` reads one RGB value by index.

| Slot | Color |
|---|---|
| 0, 1, 2 | Original background, foreground, accent |
| 3–6 | Layers 01 through 04 |
| 7, 8 | Muted and faint text |
| 9 | Focus ring |
| 10–14 | Weak, hover, active, disabled and standard opaque borders |
| 15–26 | Four state triples in the order above |

`palette_mix(a, b, percent)` interpolates in OKLab and caps the percentage
at 100. `palette_contrast(a, b)` returns the relative luminance ratio in
hundredths, from 100 to 2100. `palette_legible(ink, fill, floor)` preserves
passing ink, otherwise moving it toward black or white in OKLab. It reduces
chroma at the gamut boundary and uses the better pole if the floor cannot
be reached. Use 450 for a ratio of 4.5 to 1. The seed foreground, accent
and state colors remain as authored. Check them on their actual fills.

## Reference and limits

The implementation follows Rune's
[derivation](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tokens/palette.rs)
and [neutral status hues](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tokens/neutral.rs).
The higher-chroma seed supplies the neutral tint. Dark layers start at
OKLab lightness 0.145 or higher. State backgrounds and borders mix the
tinted surface toward each role's ink by 12% and 35%. Secondary text aims
for 4.5 and 3 on both the page and first layer. Some pairs cannot reach the
target. The solver then favors the pole with the better worst contrast.
It handles these two adjacent surfaces and single opaque fills. General
translucent fill lists, linear-light window compensation, shadow geometry
and theme loading are outside this module.

[Tests](../tests/palette.oil) embed 24 RGB values for each of nine seeds
from [Rune's palette tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tokens/palette_tests.rs).
A temporary Rust harness ran the pinned palette and legibility functions
with Rune's color conversions and neutral states, the default sRGB blend
and no elevation setup. It compared `Color::hex()` RGB bytes in slots 3–26.
All 216 fixture values matched. In a separate sample of 10,000 pairs
(Python `random.Random(421)`, two successive `randrange(1 << 24)` calls
per pair, black accent), 95 of 240,000 colors differed, by at most two
units per channel in that sample. Oil uses fixed-point matrices, packed
OKLab coordinates and a second contrast check after RGB quantization.
For example, with background `#815662` and foreground `#50d7c2`, Rune's
rounded faint ink `#aedcd3` falls below 3 on `#008674`. Crude uses
`#b0ddd4` to clear the floor.
