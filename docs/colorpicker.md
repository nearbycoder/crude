# Color picker

The [example](../examples/colorpicker.oil) starts at `#41cdb2`. The
[replay](../tests/colorpicker.replay) taps the hue strip, picks a point
on the plane and adjusts brightness and saturation to reach `#7a30ba`.
The preview, RGB numbers, hue in degrees and percentages update together.

- Use `tab` or `back` to cycle through the plane, hue strip and suggested colors.
- On the plane, left and right change saturation by one percentage point.
  Up and down change brightness by one point. Page keys change brightness
  by ten. Home and End set minimum and maximum saturation.
- Hue moves one degree per arrow or ten per page. Home and End select
  0 and 360 degrees, both red.
- Tap a swatch or use arrows to select one. Home and End pick the first
  or last. Use `press` or `enter` to apply a focused swatch.

## Using the control

Build [colorpicker.oil](../src/colorpicker.oil) after the slider module.
Reserve 22 consecutive cells per instance with a base `b` from 41000
through 48978. After creating the surface, call
`colorpicker_init(b, x, y, w, h, rgb(r, g, blue))`. The plane needs at
least 32 × 16 pixels, nine pixels above and on either side, and 44 below.
Optionally call `colorpicker_swatch(b, color)` for up to eight distinct
colors. Allow 90 pixels below the plane and 24 pixels of width per swatch.
Call `colorpicker_paint(b)` after clearing the frame.

`colorpicker_key(b, key, allowed)` and
`colorpicker_pointer(b, phase, x, y, allowed)` return the focused area
on success. The plane is 0, hue is 1 and swatches start at 2. Errors
1 (denied), 2 (miss) and 3 (invalid event) leave the model unchanged.
Use `tap` for any area. The module also supports `grab`, `move` and
`release` on the sliders. Capture clamps outside the bounds and
`escape` restores the exact starting HSV. The example driver uses taps.

`colorpicker_color(b)` returns packed 24-bit sRGB. Use
`colorpicker_set_rgb(b, color)` or `colorpicker_set_hsv(b, h, s, v)`
when idle. Gray preserves hue and black also preserves saturation.
Read HSV at offsets 4, 5 and 6 with `colorpicker_get(b, offset)`.
The setter clamps hue to 0–36000 hundredths of a degree and saturation
and brightness to 0–10000 hundredths of a percent. The pure conversion
`colorpicker_rgb(h, s, v)` wraps hue. `colorpicker_parse(code)` accepts
three or six hex digits with optional `#`, either case, no whitespace.
It returns a packed color or error 3. `colorpicker_write_hex(color)`
writes lowercase `#rrggbb` to stdout.

This subset follows Rune's [headless picker](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/color_picker.rs)
and [HSV model](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/color_picker/hsv.rs).
Coordinates include both endpoint pixels. Keyboard steps round the
edited axis only. The RGB and hex readouts are displays. Alpha, editable
fields, an eyedropper and callback hooks are outside this subset.
