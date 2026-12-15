# Crude

A UI framework written in [Oil](https://github.com/nearbycoder/oil).
Inspect a control tree, replay input and render pixels without a display,
graphics library, system fonts or PNG library. The same controls also
run in a [native Linux window](#linux-window) and in the browser.

**[Try 80 live demos](https://nearbycoder.github.io/crude/)** ·
[Showcases](https://nearbycoder.github.io/crude/?category=Showcases) ·
[Liquid metal](https://nearbycoder.github.io/crude/#material) ·
[Code editor](https://nearbycoder.github.io/crude/#codeedit) ·
[Docking workspace](https://nearbycoder.github.io/crude/#dock)

**[Quick start](https://nearbycoder.github.io/crude/#quickstart)** ·
[Plan a Mac app](https://nearbycoder.github.io/crude/#macos) ·
[Guide for coding agents](https://nearbycoder.github.io/crude/llms.txt)

Choose **Copy for agent** on the homepage and paste the guide into your
coding agent with a description of the UI you want. The same
[instructions](llms.txt) include a Bash setup for macOS on Apple silicon
and Linux on x64 or ARM64.
It rebuilds the locked Oil compiler, checks the settings console’s JSON
and renders a high-resolution PNG without a display.

[![Crude music player with an illustrated sunset, playback controls and a six-song queue](examples/library.png)](https://nearbycoder.github.io/crude/#library)

## Build an interactive app

- [Shoal, a shared Mac and Windows workspace](docs/workspace.md), runs
  the same Oil components, display list, editor and semantics on both systems.
  Try a 1,000-session sidebar, a 10,000-message history and a resource inspector.
  Build with `tools/build-workspace.sh out/Shoal.app` on Apple silicon
  or `./tools/build-windows.ps1 -Workspace out/Shoal.exe` on Windows x64.
- [Start a Mac app with Oil](docs/macos.md#start-a-project-with-omac).
  On Apple silicon, the official `omac` driver generates a portable model,
  a Crude canvas and native controls. Run
  `omac new Focus --template mac-app --menu-bar --crude` and
  `omac dev Focus --checked` to open the window.
- [Cadence](docs/macos.md) is a native AppKit countdown for Apple silicon.
  Start it in a resizable window and pause it in a menu bar popover or
  floating panel. With the sibling Oil clone and Xcode Command Line Tools,
  run `tools/build-macos.sh out/Cadence.app` then `open out/Cadence.app`.
  [Customize a brief for your agent](https://nearbycoder.github.io/crude/#macos)
  to start your own Mac project.
- [Cadence for Windows](docs/windows.md) shares the Mac timer model.
  In Windows x64 PowerShell, run `./tools/build-windows.ps1 out/Cadence.exe`
  and `./out/Cadence.exe`. Try the slider, mini timer and notification area.
  [Plan a Windows app](https://nearbycoder.github.io/crude/#windows).
- [Terminal apps](docs/terminal.md) run on Linux and Apple silicon, locally
  or over SSH. Build Studio with `tools/build-tui.sh --portable out/terminal`.
  Run `out/terminal/run`, press **F** for the scope and **Q** to quit.
- [Relay](https://github.com/nearbycoder/oil/tree/v0.4.2/bootstrap/examples/relay)
  connects a Crude desktop board and a browser to one local Oil service.
  Drag a card or add a comment. Both clients receive saved changes over
  WebSockets. [Download both clients and the server](https://nearbycoder.github.io/oil/#relay)
  for Linux x64 or ARM64. The [desktop loop](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/examples/relay/desktop/sync.oil)
  uses [x_wait_input](src/x11_wait.oil) to wake on either display input
  or a new board revision.
- [Hot reload](tools/reload/) keeps a Linux window open as you change a
  keyed Oil view. The Studio example restores focus and controls after
  successful builds and keeps the last working app after a failed edit.
- [Browser controls](docs/dom.md) pair an Oil model compiled to WebAssembly
  with native HTML controls. Try Trailbook on a narrow screen, edit a
  text field with the keyboard and copy the summary to the clipboard.
- [Daybook](https://nearbycoder.github.io/crude/daybook/) is a
  [local notebook](examples/daybook/) with keyboard navigation, search
  and saved entries. The same Oil model runs in the native test and the
  browser. The page works offline after you save it.

## Build

Crude uses the [experimental Oil 0.4.2 release](https://github.com/nearbycoder/oil/blob/v0.4.2/docs/releases/v0.4.2.md).
The [lock](oil.lock) records the exact compiler revision used by the native
gallery and tests. The [deployed gallery](https://nearbycoder.github.io/crude/oil.lock)
reports its own Oil revision. For offsets that can cross zero, see
[signed positions](docs/oil.md#signed-positions).

For headless rendering and standalone browser apps, use **macOS on Apple
silicon** or **Linux on x64 or ARM64**. Use Bash, Git, tar, `cmp`, sed and
either `shasum` or `sha256sum`. On a Mac, start `bash` in a native arm64
terminal. The full gallery executable and X11 desktop tools require Linux.
See [compiler options](docs/oil.md#choose-a-compiler) for cross-compilation,
Windows and Intel Macs.
Read Oil's [seed provenance](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#verification-and-provenance)
before running a prebuilt compiler.

Clone both repositories side by side. The snapshot helper reads the locked
commit from Git, extracts the compiler, libraries and Wasm sources into a
fresh directory and verifies the seed checksums. You can keep an existing
Oil checkout on its current branch.

```sh
git clone https://github.com/nearbycoder/oil.git
git clone https://github.com/nearbycoder/crude.git
cd crude
mkdir -p out
tools/oil-snapshot.sh out/toolchain
tools/rebuild-oil.sh out/toolchain oil
./oil build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil examples/console.oil -o crude
./crude tree | cmp - tests/default.json
./crude tree tab press
./crude png tap 350 240 > console.png
```

The rebuild checks the compiler against the host seed and prints its name.
The JSON comparison is silent on success. Use new paths for the snapshot
and binaries. For an [existing install](docs/oil.md#update-an-existing-installation),
refresh the local compiler when the lock changes. The gallery and test
scripts prepare their own snapshots by default. See the
[Oil guide](docs/oil.md) for individual test commands and upgrade checks.

## Start a desktop project

On Linux, generate a small counter with two tests, a lockfile and its own Crude
drawing, text and X11 sources. Run these commands from the Crude root
with the Oil clone beside it. Building the driver also needs Python 3.

```bash
work=$(mktemp -d)
tools/build-driver.sh "$work/odriver"
"$work/odriver" new "$work/counter" --template desktop
"$work/odriver" test "$work/counter" --checked
"$work/odriver" run "$work/counter" --checked -- --preview > "$work/counter.ppm"
```

The preview is a 360 × 228 image and works without a display. On a
local 24-bit X11 or Xwayland display, run the command below and edit
`src/main.oil` in the new project. A successful build and test run
restarts the window. Press Space or click to advance the counter.
Use Ctrl-C in the terminal to stop watching.

```bash
"$work/odriver" dev "$work/counter" --checked
```

Read the [desktop driver notes](docs/oil.md#desktop-project-driver)
for display requirements, file locks and the rendering check.

## Component gallery

The [web gallery](docs/pages.md) runs one Oil WebAssembly module per demo.
Try the controls, step through a recorded interaction and inspect its UI
tree. The [material lab](docs/material.md) has twelve finishes and two
shapes. Switch between WebGPU, WebGL 2 and software rendering.

All 80 demos render in [high resolution](docs/hd.md). The gallery scenes
and Playback export at 992 × 736, the list at 960 × 768 and the settings
console at 1488 × 960. Try the [lighting store](https://nearbycoder.github.io/crude/#store),
[mixing console](https://nearbycoder.github.io/crude/#mixdesk) or [week planner](https://nearbycoder.github.io/crude/#planner).
The gallery includes 200 additional walkthroughs across 40 demos.

[Explore 77 gallery scenes](docs/gallery.md) covering controls, workspaces, data
views, editing, motion and graphics. Type a scene name or use the arrows
to browse. Enter activates the preview and F1 returns to the list.
The following Linux commands run the same scenes. On Apple silicon, use
the [standalone headless examples](docs/hd.md#standalone-examples).

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery --list-scenes --json
out/gallery --inspect-socket stdin --scene semantics < examples/inspect.jsonl
out/gallery png library > out/player.png
out/gallery tree calendar right
out/gallery tree gallery d o c k enter
out/gallery tree rangepair grab 123 218 move 198 100 release 210 100
out/gallery tree tooltip move 360 292 at 300
out/gallery png2x spreadsheet grab 194 106 release 25 158 > out/selection.png
out/gallery png2x fxlayer right right > out/radio.png
out/gallery tree grapheme ctrl+a paste "é🇯🇵👩🏽‍💻" shift+left
out/gallery --scene adaptive --size 296x368 --snap out/mixer.png
out/gallery png2x vector right > out/fox.png
out/gallery --scene motion --script examples/motion.json --at 0.75 --snap out/car.png
out/gallery --scene motion --fps 2 --frames 8 --cols 2 --strip out/ride.png
out/gallery --scene motion --fps 8 --frames 16 --trace out/ride.jsonl
```

Use `png2x`, `rgb2x` or `window2x` for high-resolution gallery output.
The same taps, drags and tree coordinates work in both sizes. The original
`png`, `rgb` and `window` commands keep their existing dimensions.

The native gallery and Pages use the same locked Oil revision by default.
For local native development, set `OIL_HOME` to use a specific working
tree, including its fixed and decimal source files.
The [gallery guide](docs/gallery.md) includes all controls, script syntax,
[window instructions](docs/gallery.md#desktop) and example-specific limits.
To inspect the model behind a visible window, append
`--inspect-socket PATH` to the gallery window command. The
[desktop inspector](docs/inspect.md#inspect-a-visible-window) shares input,
revisions and rendering with the person using the window.

[Capture frame strips](docs/strip.md) and [trace movement](docs/trace.md)
with a virtual clock. [Load a PNG](docs/image.md) with `--image` in the bitmap scene, drive
[keyed accessibility actions](docs/semantics.md) in Studio, or exercise
[one million variable-height rows](docs/virtuallist.md) in Build History.
[Pixeldiff](docs/pixeldiff.md) reports RGB differences, bounds and the first
mismatch for regression checks.

[Soundcheck](docs/adaptive.md) reflows as its X11 window resizes.
[Team settings](docs/forms.md) tests validation with delayed replies.
The [grapheme editor](docs/grapheme.md) moves by Unicode 17 clusters.
[North Head](docs/transition.md) lets you reverse a transition or drag
a panel closed.

## Agent inspector

Use [the inspector](docs/inspect.md) over stdin or a private Unix socket
to find a control, apply a revision-checked action and inspect the result
without restarting the model. The [sample session](examples/inspect.jsonl)
raises Studio volume from 25 to 30. Run it with the command above.
Read-only mode denies edits. PNG writes require an explicit output directory.

## Input, services and views

[![A rendered Crude panel with three settings](examples/console-2x.png)](https://nearbycoder.github.io/crude/#console)

Build this view with `tools/build-hd.sh console out/console` and run
`out/console png > out/console.png`. The [standalone build guide](docs/hd.md#standalone-examples)
covers the other examples.

`tab` and `back` move focus, `press` toggles the focused control,
and `tap X Y` activates the control containing a pixel. Each invocation starts
from a fresh model. Actions run in argument order. Invalid events fail
before emitting a partial tree or image.

[ui.oil](src/ui.oil) holds label, focus, checked state and bounds.
The action pipeline uses Oil's `defer`, `and_then` and `run`.
An injected permission service can reject an action before it mutates
focus or selection. The caller matches success and error results.
[widgets.oil](src/widgets.oil) paints the same nodes that the JSON tree exposes.
The control panel is in [examples/console.oil](examples/console.oil).

Run `tests/verify.sh` for geometry, denied actions, focus and input tests.
The suite uses Bash, Python 3 with its standard library and Node.js. Install `jq` for
additional JSON checks. The library and examples run entirely in Oil.
It checks the tree and PNG against checked-in outputs and compares equivalent
keyboard and pointer actions. Set `OIL` to override the compiler path.
An optional `QEMU_AARCH64` executable enables ARM64 comparisons on x64.
For optional [comparisons with pinned Rune sources](docs/rune.md#reference-checks),
run `tests/rune.sh /path/to/rune`. These separate tests use Rust and Cargo.

## Keyboard list

[The list example](examples/list.oil) separates focus from selection. Use
`up` and `down` to move without wrapping, `home` and `end` to jump, and
`enter` to select. Repeating `enter` preserves the selection. Replay these
keys to pick CPU time and return focus to wall time.

```sh
./oil build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/list.oil examples/list.oil -o metric-list
./metric-list tree down enter up
./metric-list png down enter up > metrics.png
```

The `rgb` mode writes 480 × 384 RGB24 pixels, top row first, without
a header. On Linux x64, set `QEMU_AARCH64` when running `tests/verify.sh`
to compare the raw frames across both targets before and after the replay.
The example accepts scripted key names. It does not need a window server.

## Sliders

See [Pitch Lab](docs/precision.md) for signed values, fractional steps
and fine pointer control in the gallery.

[Playback](examples/playback.oil) has a stepped volume control, a scrubber
and a loop range with two independently focusable handles. Run the same
edit with the keyboard and pointer. Both replays leave volume at 40,
position at 160 and the loop at 25–75 with its upper handle focused.

[![The initial Playback panel](examples/slider-2x.png)](https://nearbycoder.github.io/crude/#slider)

```sh
./oil build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/slider.oil src/script.oil examples/playback.oil examples/slider.oil -o slider
./slider tree right right right tab pageup tab right tab left
./slider tree tap 208 126 tap 348 210 tap 148 294 tap 348 294
./slider a11y set 42
./slider png grab 155 126 move 185 600 release 215 600 > playback.png
```

- `tab` and `back` cycle through enabled handles. Arrows move one keyboard
  step, `pageup` and `pagedown` move ten, and `home` and `end` jump to
  the active limits. `increment`, `decrement` and `set N` provide numeric actions.
- `tap X Y` jumps on the track. `grab X Y` starts a drag, `move X Y`
  updates it, `release X Y` commits and `escape` restores the starting
  value. Dragging a knob preserves the grab offset outside the row.
- `tree` reports the current value, limits, step, focus and row bounds.
  `a11y` reports a key, name, states and a numeric range in the order
  `[value, min, max, keyboardStep]`. Mixed values are `null`. Each loop
  handle exposes the limit imposed by its partner. `png` and `rgb` use
  the same geometry as pointer input. The default size is 496 × 368.

In a column, call [`slider(label, min, max, step, value)`](src/slider.oil),
`scrubber(label, min, max, value)` or
`range_slider(label, min, max, step, low, high, gap)`. Use unsigned
integers through 4,294,967,295. The maximum must exceed the minimum by a
whole number of positive steps. Initial values must lie on that grid.
The gap must span whole steps and fit between the handles. Invalid
construction fails before drawing. Input clamps to the active limits and
rounds halfway values up. Scrubbers use single units for pointer input
and approximately one twentieth of their span for keyboard input.

Configure a handle by index with `slider_keyboard_step`, `slider_mixed`,
`slider_rtl` or `disable_slider`. Use `slider_key`, `slider_pointer` and
`slider_action(index, action, value, allowed)` for events. Match their
Oil results for the handle index or an error code. Denial (1), a miss
(2) or an invalid event (3) leaves focus, capture and values unchanged.
Call `paint_sliders()` to draw. `tests/verify.sh` exercises denied actions,
capture, cancellation, exact pixels and equivalent replays.

## Timed replay

The [Playback script](examples/playback.json) uses a subset of
[Rune's event format](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/tooling/script.rs).
The following commands sample the first drag halfway through, save the
final frame and inspect the final accessibility ranges.

```sh
./slider --script examples/playback.json --at 0.2 --tree -
./slider --script examples/playback.json --snap final.png
./slider --script - --a11y - < examples/playback.json
./slider --size 640x480 --script tests/resize.json --tree -
```

Supply one output flag, `--tree`, `--a11y`, `--snap` or `--rgb`, with a
new path or `-` for stdout. Files are created without execute permission
and respect your umask. Existing files are never replaced. The input can
be an array of events or an object containing an `events` array.
Times are seconds from zero with up
to three decimal places. Events run in order without sleeping. Omit
`--at` to finish the replay. Set `--size WIDTHxHEIGHT` to lay out the
panel before processing events. Playback accepts 384 × 368 through
2048 × 2016. Pixel coordinates are relative to the chosen size.

- `{"t":0.1,"type":"key","name":"Right"}` uses the focused control.
- `{"t":0.2,"type":"tap","key":"position"}` resolves a named control.
  Assign a unique printable ASCII key with `control_key(index, name)`.
  Numeric-only keys are reserved. Use `find_key(name)` to get the index
  or 512 on a miss.
- `{"t":0.4,"type":"drag","x":148,"y":126,"dx":60,"dur":0.4}` samples
  an eased drag. Use signed integer `dx` and `dy` offsets. A drag takes
  0.3 seconds by default and releases 0.02 seconds after the move.
  `tap` and `click` default to a 0.08 second hold. Explicit `down`,
  `move` and `up` events allow individual pointer samples.

Keep gestures non-overlapping. This reader accepts up to 4,096 events,
1 MiB of input, one day of virtual time, coordinates from 0 to 9,999
and plain ASCII names up to 63 bytes without JSON escapes. Unsupported
fields and malformed scripts fail before opening the destination.

## Linux window

[The window example](examples/window.oil) runs the Playback panel on a
local X11 or XWayland server. It uses Oil's local stream API to speak
the [X11 protocol](https://www.x.org/releases/X11R7.7/doc/xproto/x11protocol.html)
directly. The server must have a little-endian 24-bit TrueColor root
visual with 32-bit pixels. The default window uses the same size range as
headless Playback. For a 2× window, use `tools/build-hd.sh window out/playback`
and launch `out/playback` with the same socket and cookie arguments. Resizing cancels any active drag and calls
`reflow_column` to reposition the controls while retaining their keys,
focus and committed values.

```sh
./oil build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/slider.oil examples/playback.oil src/x11.oil src/x11_controls.oil examples/window_loop.oil examples/window.oil -o playback
# For a local DISPLAY such as :0 or :1.0 with cookie authentication
number=${DISPLAY#:}
socket="/tmp/.X11-unix/X${number%%.*}"
xauth list "$DISPLAY" | awk '$2 == "MIT-MAGIC-COOKIE-1" { print $3; exit }' | ./playback "$socket" --cookie
```

Only supply a cookie to your own trusted local display. The optional
`--cookie` flag reads 32 hexadecimal digits from standard input. Omit
the flag and pipe if your server already authorizes local clients.
Tab and Shift+Tab change focus. Drag with the primary button. Escape or
loss of focus cancels a drag. Press Q or close the window to print the
final control tree and exit.

For an event loop that also listens to a service, add
[src/x11_wait.oil](src/x11_wait.oil) after `src/x11.oil` and reserve cells
63512–63517. After `x_connect`, call `x_wait_input(stream, timeout_ms)`
with an Oil stream handle, or zero to watch just the display. The timeout
is 0–60000 ms. On success, zero means timeout. Bit 0 means call
`x_packet()`, bit 1 means read the stream, and both can be set. A closed
peer also wakes the loop. Handle EOF or an error on the next read.
Waiting itself consumes no input. Keep reads bounded so the window
continues to respond while a large message arrives.

Run `tests/window.sh` with Xvfb installed, or set `XVFB` to its binary
path when running `tests/verify.sh`. The test creates a private display
and cookie, sends events to its own window and compares pixels read
back from the server with headless output. Set `QEMU_AARCH64` as above
to run the window checks on both targets.

## Performance notes

Crude batches RGB output, fills rounded panels by scanline and draws only
visible glyph samples. In 40 alternating runs on one Linux x64 host, median
992 × 736 spreadsheet PNG export fell from 68.19 ms to 22.04 ms. This
includes startup, drawing, encoding and file output. See the
[performance guide](docs/performance.md) for native and Wasm results,
reproduction commands and byte-for-byte checks.

## Scope

[Rune](https://github.com/anomalyco/rune) inspired the headless workflow.
See [compatibility and Oil dependencies](docs/rune.md) for the reference
revision, verified behaviors and remaining work. The software renderer uses
an RGB surface up to 2048 × 2016 logical pixels. The original pixel font
and the [2× renderer](docs/hd.md) use bundled glyphs.
Its PNG encoder uses uncompressed DEFLATE blocks. Other native hosts,
OS accessibility bridges, Unicode shaping and native GPU rendering remain open.

MIT licensed.
