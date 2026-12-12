# Gallery

[Try the live web gallery](https://nearbycoder.github.io/crude/) or read the [browser guide](pages.md).

Use the same scene, input handlers and painter from a script, the command
line or a Linux window. Each example is an independent Oil program fragment.
The [scene manifest](../examples/scenes.txt) sets their order.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery --list-scenes --json
out/gallery tree combo s f tap 88 130
out/gallery png2x gallery pagedown pagedown down down down down > out/lookout.png
out/gallery --scene motion --script examples/motion.json --at 0.75 --snap out/car.png
out/gallery --scene editor --script - --tree - <<'JSON'
[{"type":"type","text":"South"},{"t":0.4,"type":"key","name":"End"}]
JSON
```

The build script resolves paths from the repository root. Its first argument
is a new executable path. Its optional second argument is `linux-arm64` or
`linux-x64`. The default is the host. The build extracts [the locked Oil
toolchain](oil.md). Set `OIL_HOME` to try a working tree or `OIL` to
override the host compiler.
[The registry generator](../tools/registry.oil) emits static dispatch in Oil
so every call is checked for its argument types and effects. The resulting
executable needs no scripts, dynamic libraries, fonts or assets to run.

## Scene index

Each link describes the module API, controls and limits. The matching files
in `src/`, `examples/` and `tests/` use the scene name.

| What to try | Scenes |
|---|---|
| Activate a button, select layers, choose a waveform or inspect a planet | [button](button.md), [checkbox](checkbox.md), [radio](radio.md), [tabs](tabs.md) |
| Search airports, open a submenu, confirm an archive or position a map callout | [combo](combo.md), [menu](menu.md), [dialog](dialog.md), [overlay](overlay.md) |
| Pause expiring notifications and change transfer progress | [toast](toast.md), [progress](progress.md) |
| Change weights, span tracks, scroll a million rows or resize two panes | [flex](flex.md), [grid](grid.md), [scroll](scroll.md), [split](split.md) |
| Reorder a mixer, expand a directory, sort departures or select a leap day | [state](state.md), [tree](tree.md), [table](table.md), [calendar](calendar.md) |
| Replace selected text and try context-specific commands | [editor](editor.md), [shortcuts](shortcuts.md) |
| Scrub a cable car ride or retarget a moving spring | [motion](motion.md), [spring](spring.md) |
| Move a sunset, inspect a vector path, zoom a landscape or switch plot types | [gradient](gradient.md), [vector](vector.md), [bitmap](bitmap.md), [chart](chart.md) |
| Pick a color, compare palettes, wrap text or inspect Unicode scalars | [colorpicker](colorpicker.md), [theme](theme.md), [paragraph](paragraph.md), [utf8](utf8.md) |
| Inspect Studio actions and navigate a variable-height build log | [semantics](semantics.md), [virtuallist](virtuallist.md) |
| Tune signed gain, pitch and pan, or resize a three-channel mixer | [precision](precision.md), [adaptive](adaptive.md) |
| Edit grapheme clusters or validate a team settings form | [grapheme](grapheme.md), [forms](forms.md) |
| Crossfade a lighthouse at sunset and drag its station log closed | [transition](transition.md) |
| Dock panels, follow routes, reorder tabs or rename a sidebar entry | [dock](dock.md), [navigation](navigation.md), [tabstrip](tabstrip.md), [sidebar](sidebar.md) |
| Filter a file tree or select a rectangle in a sheet with frozen columns | [filetree](filetree.md), [spreadsheet](spreadsheet.md) |
| Reorder tracks, swipe a card or pull a sheet between stops | [sortable](sortable.md), [swiperow](swiperow.md), [sheet](sheet.md) |
| Pan a depth chart, hover over a station or expand a trail guide | [zoompan](zoompan.md), [tooltip](tooltip.md), [disclosure](disclosure.md) |
| Switch image filters, choose film stock or pick a color palette | [segmented](segmented.md), [select](select.md), [palette](palette.md) |
| Edit date and time segments, scrub a number, trim a range or spin a clock wheel | [datetime](datetime.md), [numberfield](numberfield.md), [rangepair](rangepair.md), [picker](picker.md) |
| Format a selection, edit code or stream Markdown | [richtext](richtext.md), [codeedit](codeedit.md), [markdown](markdown.md) |
| Compare two files or follow a log with ANSI escape sequences | [diffview](diffview.md), [ansilog](ansilog.md) |
| Connect graph ports and trim clips on a timeline | [nodegraph](nodegraph.md), [timeline](timeline.md) |
| Adjust layered effects, explore path fills and joins or animate a queue | [fxlayer](fxlayer.md), [pathdraw](pathdraw.md), [springs](springs.md) |
| Explore [high-resolution](hd.md) desktop apps | [preferences](preferences.md), [inbox](inbox.md), [planner](planner.md), [board](board.md) |
| Mix channels, browse a queue or compare streams | [mixdesk](mixdesk.md), [library](library.md), [analytics](analytics.md) |
| Plan a trip or customize a lamp | [booking](booking.md), [store](store.md) |
| Compare liquid metal, mesh, dither and nine more finishes on bars and cards | [material](material.md) |
| Move items and inspect which views retain their state | [keyed](keyed.md) |

## Input and output

Use `out/gallery MODE NAME [ACTIONS...]`. For a full-resolution frame,
choose `png2x` or `rgb2x`. Both produce 992 × 736 pixels for any scene
or 1600 × 1024 for the gallery browser. The [drawing guide](hd.md)
explains how the renderer keeps the same input coordinates at both sizes.

The original `png` and `rgb` modes keep the size of the layout. Most scenes
use 496 × 368. Ten [showcases](../examples/highres.txt) use 992 × 736.
Their embedded preview uses half scale, with a `scale` field on the
parent group. Trees and scripts always use original scene coordinates.
For Soundcheck, use `--scene adaptive --size 296x368` with any flag output.
The supported range is 240 × 180 through 2048 × 2016.
The special name `gallery` opens the 800 × 512 browser. Coordinates within
the embedded scene are local to its group at (272, 88). The scene tree is
the last group's child. Selecting a different scene resets the example's
workspace and relative clock. Returning focus with F1 preserves the scene.

- `tree` and `a11y` print the same accessible JSON. Fields after the role
  depend on the scene. `rgb` emits RGB24, row by row. `png` emits a PNG.
- Use named keys such as `right`, `press`, `tab` and `back`, a single
  printable character, `tap X Y` or `at MS`. The [decimal sliders](precision.md)
  also accept `set N`. Use `paste TEXT` to replace a selection in the
  grapheme, editor, forms, sidebar, numberfield, richtext or codeedit
  scene in a single operation when an editable field accepts it. Times are absolute integer
  milliseconds and must never decrease. See [the editor replay](../tests/editor.replay).
- `denied` submits the same input without permission. Ticks still run.
  `paint-tree` checks the semantic state after painting.

Use the [JSON-RPC inspector](inspect.md) for a persistent model, selector
queries, revision checks and step-by-step virtual time.

See [frame strips](strip.md) to capture multiple frames in one image or
[motion traces](trace.md) to report geometry and changed pixels as JSONL.
Use [`--image FILE`](image.md) to import a PNG in the bitmap scene.
[Pixeldiff](pixeldiff.md) compares saved RGB frames with a per-channel
tolerance and reports changed pixel bounds.

The flag form takes `--scene NAME` and one of `--tree`, `--a11y`, `--rgb` or
`--snap` with a new pathname or `-` for stdout. Omitting the scene selects
the browser. `--script FILE` reads an array or an object containing `events`.
Use `-` for stdin. `--at SECONDS` samples state at a specified time,
including events at that instant. Omit it to run through the final event.

| Event | Meaning |
|---|---|
| `{"type":"key","name":"Right","t":0.1}` | Named key, normalized to lower case |
| `{"type":"key","name":"Right","alt":true}` | Move a spreadsheet column. Boolean modifiers are `shift`, `ctrl`, `cmd` and `alt`. Cmd maps to Ctrl. |
| `{"type":"wheel","x":168,"y":133,"dy":32,"ctrl":true}` | Zoom at a point in Soundings. Omit Ctrl to pan. |
| `{"type":"magnify","delta":0.25}` | Magnify at the previous pointer position. Supply both coordinates to move the focus point. |
| `{"type":"scroll","x":168,"y":133,"dy":-100}` | Ease out over `dur` seconds, default 0.2 |
| `{"type":"resize","dw":-200,"dh":12}` | Smoothly resize standalone Soundcheck by a signed amount over `dur` seconds, default 0.3 |
| `{"type":"tap","x":224,"y":300}` | Immediate primary tap, also accepts `click` or an omitted type |
| `{"type":"type","text":"Mt Hood","every":0.05}` | UTF-8 scalars, case preserved, first at `t`, default spacing 0.035 seconds |
| `{"type":"paste","text":"é🇯🇵"}` | Immediate text replacement, also accepts `{"paste":"é🇯🇵"}` |
| `{"type":"shortcut","chord":"Ctrl+Shift+B"}` | Named chord in the shortcuts scene |
| `{"type":"down","x":248,"y":144}` | Capture a control, follow with `move` and `up` at integer coordinates |
| `{"type":"cancel"}` | Cancel the active capture |
| `{"type":"drag","x":248,"y":144,"dx":100,"dur":0.4}` | Eased drag with signed `dx` and `dy`, default 0.3 seconds plus a 0.02 second release delay |

Wheel and scroll use signed `dx` and `dy` in pixels. Positive motion moves
content right or down. The chart, list, file tree, grid, open dialog and
menu implement wheel input. Use `wheel X Y DX DY`, `ctrl+wheel X Y DX DY` or
`magnify X Y DELTA` on the command line. Wheel, scroll and magnify need
either both coordinates or a previous position on this visit. A pointer
exit clears it. A captured drag rejects these gestures. Deltas take up to
six decimal places and have magnitude below 10,000. The gallery validates
wheel metadata (`precise`, `notch`, `momentum`, `time`) and wheel or magnify
phases (`began`, `moved`, `ended`). They do not synthesize inertia.

Timed scroll and resize sample a 120 Hz curve, with durations clamped to
at least 10 ms and limited to 600 s. Resize uses the current dimensions
as its starting point and clamps each dimension to the supported range.
Choose a strip crop that fits every frame. Traces require constant size.

An omitted `t` means zero. Use ordered, non-overlapping events. The parser
checks all event shapes, including events after a cutoff. Only dispatched
events undergo scene-specific checks. The limits are 4,096 objects, 1 MiB
of input, one day and millisecond precision. The `text` and `paste` fields accept UTF-8
and JSON escapes, including paired UTF-16 surrogates, up to 128 decoded
bytes. NUL and invalid UTF-8 are rejected. The active scene decides which
characters it accepts. Other strings take at most 63 plain ASCII bytes
without escapes. Bad input fails before opening the output.
Buttons, dividers, range thumbs, sortable rows, docks, text selections
and timeline clips are among the targets that accept pointer capture.
Use `grab X Y`, `move X Y`, `release X Y` or
`escape` on the command line. The browser routes captured input outside
the preview until release, Escape or loss of focus. Dragging uses the same
curve in [frame strips](strip.md) and single snapshots.
For [Tide Watch](tooltip.md), use `move 360 292 at 300` to open the pier
card without pressing a button. Follow with `pointer-leave at 500` to close it.

## Desktop

For local X11 and XWayland with the same requirements as
[Playback](../README.md#linux-window), pass the socket and optional cookie.

```sh
number=${DISPLAY#:}
socket="/tmp/.X11-unix/X${number%%.*}"
xauth list "$DISPLAY" | awk '$2 == "MIT-MAGIC-COOKIE-1" {print $3; exit}' | out/gallery window "$socket" --cookie
```

Only send credentials to your own trusted display. Append `--scene NAME`
after `--cookie` to open a scene directly. Use `--image PATH` with
`--scene bitmap` or the browser to load a PNG on startup. Open `--scene adaptive` for a
resizable Soundcheck window. Other scenes and the browser have fixed sizes.
Replace `window` with `window2x` to open the high-resolution browser or
a single high-resolution scene. The desktop client converts pointer events
and resize requests to logical coordinates. Use the original `window` mode
for the desktop inspector.
Append `--inspect-socket PATH` to opt into [live JSON-RPC inspection](inspect.md#inspect-a-visible-window).
This requires a private Unix socket path, excludes `--image` and limits
the inspected mixer to 1024 × 900.

In the browser, click a scene or browse with arrows, Page Up, Page Down, Home and End.
Type a scene name while the list has focus to jump there. The header shows
the current prefix for one second after the last key. Repeat a single
initial to cycle matches. Backspace shortens the prefix and Escape clears
it. Try `out/gallery tree gallery r i c h enter` to focus the rich editor.
Enter activates the preview. F1 switches between preview and list.
Use Ctrl+Q or the window close button to exit and print the final tree.
X11 buttons 4–7 deliver 32 pixels per notch to scenes with wheel support.
Shift selects the horizontal axis. The sidebar and other scenes use arrow
keys. Right-click opens the sky map menu at the pointer. The host uses the
first two X11 keyboard levels, including Latin-1 and Unicode KeySyms.
Editors and the spreadsheet support Shift selection. Composed dead keys, IME, the system
clipboard and desktop shortcut registration are outside this host.

## Adding and checking a scene

For a scene called `name`, define `name_scene_setup()`, `name_scene_key(key,
allowed)`, `name_scene_tap(x,y,allowed)`, `name_scene_tick(ms)`,
`name_scene_paint()` and `name_scene_tree()`. See [button](../examples/button.oil).
The module and example share 8,000 cells starting at 41000. Repaint the
whole viewport and keep model state intact. Input returns an Oil result.
A tick reports whether the frame needs repainting. The tree writes one
JSON object followed by a newline.

The manifest accepts 1–99 unique names, each up to 16 lowercase ASCII
letters and digits, starting with a letter. The browser reserves `gallery`.
The build scans the example for these optional declarations, starting
at the left margin with the same spacing as the required hooks.

```oil
fn name_scene_pointer(phase: bytes, x: u64, y: u64, allowed: bool) -> result needs { native }
fn name_scene_text(value: bytes, allowed: bool) -> result needs { native }
fn name_scene_hover(x: u64, y: u64, inside: bool) -> bool needs { native }
fn name_scene_wheel(x: u64, y: u64, dx: u64, dy: u64, mods: u64, allowed: bool) -> result needs { native }
fn name_scene_magnify(x: u64, y: u64, delta: u64, allowed: bool) -> result needs { native }
```

Accept `down` to capture subsequent `move`, `up` or `cancel` events.
Return `err(2)` on a missed press to allow an ordinary window tap.
Text handles a complete paste. Hover receives uncaptured motion and
returns whether to repaint. Use `move X Y` and `pointer-leave` to replay
hover, including in scripts and the inspector. Leaving the embedded
preview sets `inside` to false. Wheel and magnify receive local pixels
and signed millionths biased by 1,000,000,000,000. Modifier bits are 1 for
Shift, 4 for Ctrl or Cmd and 8 for Alt. Use `wheel_offset` with one cleared
cell per axis to retain partial rows across wheel events.

Register a new 992 × 736 scene in [highres.txt](../examples/highres.txt)
as well as [scenes.txt](../examples/scenes.txt) when its input coordinates
already span the full canvas. A 496 × 368 layout gets the 2× renderer
automatically on the web and in high-resolution gallery modes. Add the scene to the [web catalog](../site/catalog.txt)
and supply independent logic tests and a
one-line `.replay` with a key and a tap. [The suite](../tests/gallery.sh)
checks output before and after replay, denied actions and painting. With
`jq` available it also parses every tree and checks the composed view
against the standalone example after navigation. Set `QEMU_AARCH64` on
x64 for cross-target tests. [The private X11 tests](../tests/window.sh)
compare the desktop output with headless reference runs.
