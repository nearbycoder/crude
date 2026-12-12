# Desktop Preferences

Choose a pane on the left and adjust the controls under the desktop preview.
Changes apply immediately and stay in effect as you move between panes.
The landscape, app icons, Notes window and message cards are illustrations
of your settings. Interact with the controls below them.

## Five walkthroughs

Each command starts with the defaults. Use `png` in place of `tree` and
redirect stdout to a file to inspect the corresponding 992 x 736 frame.

1. **Appearance** starts on Light. Move right to Dark, pick the violet
   swatch, enlarge the Notes list to 22 pt and switch on bold text.
   The accent also colors the selected pane, focus outlines and switches.

   ```sh
   out/gallery tree preferences right tap 664 480 tap 848 571 tap 925 663
   ```

2. **Wallpaper** hides the Notes window for an unobstructed view. Select
   Dusk to replace the sun with a crescent, drag brightness to 86% and
   hide the birds. Switch off Sun and moon to remove the reflection too.

   ```sh
   out/gallery tree preferences tap 87 186 tap 887 388 grab 847 479 move 806 484 release 800 491 tap 922 664
   ```

3. **Dock** moves the app icons to the left edge. Shrink them to 16 px
   and remove the glass backdrop. The dots still mark the two open apps.

   ```sh
   out/gallery tree preferences tap 112 247 tap 640 389 tap 614 477 tap 922 572
   ```

4. **Windows** centers Notes, rounds its corners to 24 px, then hides
   the shadow and title bar. Try `r` once to restore this pane's defaults
   and again to undo the reset.

   ```sh
   out/gallery tree preferences 4 tab left tab end tab press tab press
   ```

5. **Notifications** centers the two sample alerts, enlarges their text,
   stacks them and conceals the message bodies. The preview description
   in the tree hides the content as well.

   ```sh
   out/gallery tree preferences 5 tab left tab end tap 921 661 tap 923 575
   ```

## Input and timing

- Press `1` through `5` to select a pane. Tab and Back move focus forward
  and backward through the sidebar, four settings and reset button.
  With the sidebar focused, Up and Down select panes and Enter moves
  into the first setting.
- Use Left and Right to change a value, Home and End for its limits, and
  Space, Enter or Press to toggle a switch or advance a choice. Sliders
  also accept Up to increase and Down to decrease.
- Tap a slider track or drag its thumb. A captured drag continues outside
  the row. Escape restores the original value. A changed value or pane
  clears any pending reset undo.
- Auto uses the scene clock. Every six seconds it alternates between
  light and dark, starting in light mode. Compare the two samples below.

```sh
out/gallery tree preferences end at 5999
out/gallery tree preferences end at 6000
out/gallery tree preferences 2 tab right r r
out/gallery tree preferences grab 731 571 move 614 571 escape
```

## Model and limits

[The model](../src/preferences.oil) uses 32 consecutive cells. Call
`preferences_init(base)` with a start in 41000..48968, then pass the same
base to `preferences_key`, `preferences_pointer`, `preferences_tick` and
`preferences_get(base, pane, row)`. Panes are zero-based. Row 0 holds the
current pane, rows 1..4 are settings and row 5 invokes reset or undo.
Keys and pointer events return the focused row on success, or errors
1 for denied input, 2 for a miss and 3 for an unsupported or conflicting
action. The [scene](../examples/preferences.oil) uses local physical
coordinates for taps, pointer capture and accessible bounds. Its tree
exposes the active panel, selected tab, radio choices, slider ranges,
switches, reset button and a description of the preview.

Settings are local to the running example. A fresh setup restores the
defaults. No operating system settings, wall clock, real messages or
persistent accounts are used. Text size and weight affect the sample
content only. Window geometry and dock placement use fixed presets.
