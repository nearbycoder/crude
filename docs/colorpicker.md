# Color picker

The [example](../examples/colorpicker.oil) starts at `#41cdb2`. The
[replay](../tests/colorpicker.replay) taps the hue strip, picks a point
on the plane and adjusts brightness and saturation to reach `#7a30ba`.
The preview, RGB numbers, hue in degrees and percentages update together.

Build the [gallery](gallery.md) and try these actions. The PNG shows
half-transparent red over alternating light and dark tiles.

```sh
out/gallery tree colorpicker grab 216 64 move 315 70 release 264 64
out/gallery png colorpicker tap 400 48 paste '#ff000080' > out/half-red.png
out/gallery tree colorpicker tap 400 48 0 F a 8 enter
out/gallery tree colorpicker tap 400 48 paste '#f008' tap 40 344 tap 84 304 tap 96 344 tap 370 344
out/gallery tree colorpicker tab up tab pagedown tab home tab pagedown
```

- `tab` and `back` cycle through the plane, red, green, blue, alpha, hex,
  Save, occupied saved and recent slots, hue and suggested colors.
- Drag Alpha from transparent (0) to opaque (255). Escape cancels a drag.
  Each RGBA channel steps by one with arrows or ten with page keys.
  Home and End select the byte limits. RGB edits keep the current alpha.
- Tap the preview to replace the hex value. Type 3, 4, 6 or 8 digits
  with optional `#` and press Enter. Backspace erases a digit. Delete
  clears the draft. Escape or leaving the field discards uncommitted
  edits. Paste applies a valid code immediately. The last digit or pair
  in a 4- or 8-digit code gives alpha. RGB codes set alpha to 255.
  Incomplete drafts leave the preview unchanged.
- Save keeps the current RGBA color. Recent tracks committed selections,
  including drag releases. Each row holds four distinct colors, newest
  first, until scene reset. Tap or press Enter to recall a color.
  Reusing one moves it to the front of Recent.
- On the plane, left and right change saturation by one percentage point.
  Up and down change brightness by one point. Page keys change brightness
  by ten. Home and End set minimum and maximum saturation.
- Hue moves one degree per arrow or ten per page. Home and End select
  0 and 360 degrees, both red.
- Tap a suggested color or use arrows to select one. Home and End pick the first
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
`escape` restores the exact starting HSV.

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

## Optional RGBA model

Reserve 36 cells at 41000–48964 for `colorpicker_init_rgba(b, x, y, w, h, rgba)`.
Use `colorpicker_rgba(b)`, `colorpicker_set_rgba(b, rgba)` and
`colorpicker_parse_rgba(code)` for packed straight `0xRRGGBBAA` values.
The RGB getter and setters still use 24 bits. Use `colorpicker_rgba_key`
and `colorpicker_rgba_pointer` with the original signatures. Route the
alpha strip to `colorpicker_alpha_pointer(b, phase, pos, span, allowed)`
with a local horizontal pixel offset and width minus one. Use
`colorpicker_activate(b, area, allowed)` for extra buttons and fields
(11–14 RGBA, 15 hex, 16 Save, 17–20 saved, 21–24 recent) and
`colorpicker_text(b, value, allowed)` for a complete hex paste.
The scene supplies the extra layout and uses
`colorpicker_checker(x, y, w, h, rgba, ramp)` for the preview, swatches
and alpha ramp. Blending uses encoded sRGB and a single rounding per byte.

This subset follows Rune's [headless picker](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/color_picker.rs)
and [HSV model](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/color_picker/hsv.rs).
Coordinates include both endpoint pixels. Alpha steps in bytes. Hex editing
replaces the whole code and rejects whitespace. RGB fields support stepping
only. The picker omits an eyedropper, callbacks and persistent storage.
