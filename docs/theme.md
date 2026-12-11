# Semantic themes

[`theme_palette(mode, accent)`](../src/theme.oil) accepts dark (0), light
(1) or high contrast on black (2) and an opaque 24-bit `rgb` value. Match
`ok(kit)` for an immutable palette or `err(3)` for an invalid input.
Multiple palettes can share the same frame. Pass the kit to each painter.

```oil
match theme_palette(1, rgb(255, 189, 76)) {
    ok(kit) {
        surface(200, 80, theme_page(kit));
        let ink = theme_frame(kit, 12, 12, 176, 56, true, false);
        text(76, 33, "SAVE", 2, ink)
    }
    err(code) { let failed = fault("theme", code); }
}
```

| Token or helper | Use |
|---|---|
| `theme_mode`, `theme_seed` | Recover the original choices. Use `theme_palette(new_mode, theme_seed(kit))` to avoid color drift. |
| `theme_page`, `theme_layer`, `theme_border`, `theme_stroke` | Canvas, control fill, outline and outline width in pixels |
| `theme_text`, `theme_muted` | Primary and secondary ink on either surface |
| `theme_accent`, `theme_on_accent` | Resolved accent for highlights and focus, and ink over the accent fill |
| `theme_frame(kit, x, y, w, h, selected, focused)` | Paint a rounded control with independent focus ring and selection. Returns label ink. |
| `theme_switch(kit, x, y, on)` | Draw a 56 × 30 switch at its top left. The caller owns input and state. |
| `theme_contrast(a, b)` | Approximate RGB contrast in hundredths. 450 means 4.5 to 1. |

The [example](../examples/theme.oil) switches modes and accents immediately.
Tab and Down advance between mode, accent and the waveform switch. Back
and Up reverse. Left and Right wrap within the focused group. Press or
Enter cycles forward. Home and End pick the endpoints. Tap any option or
the preview row. The header shows the resolved accent's contrast against
the page. The [replay](../tests/theme.replay) selects light and sky.

The design follows Rune's [semantic palette](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tokens/kit.rs)
and [contrast adjustments](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/tokens/contrast.rs).
Crude fixes the neutral colors and adjusts the accent toward black or white in
32 sRGB steps. It uses fixed-point [relative luminance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html#dfn-relative-luminance)
with headroom above 4.5 for both normal palettes and 7 for high contrast on
both surfaces. [Tests](../tests/theme.oil) also check text and switch colors.
The subset omits OKLab, translucent colors, theme file loading and system
appearance detection. Existing painters keep their own colors.
