# Crude

A headless UI framework written in [Oil](https://github.com/nearbycoder/oil).
The first example has one control tree, two ways to inspect it and scripted
keyboard and pointer input. It runs without a display, graphics library,
system fonts or PNG library.

![A rendered Crude panel with three settings](examples/console.png)

## Build

Clone the repositories side by side. The compiler and example run on Linux
x64 or ARM64. The commands below use the x64 compiler. For ARM64, use
`oil-linux-arm64`. Seeds before [430ec69](https://github.com/nearbycoder/oil/commit/430ec69)
also require `--target linux-arm64` on each ARM64 build.

```sh
git clone https://github.com/nearbycoder/oil
git clone https://github.com/nearbycoder/crude
cd crude
../oil/bootstrap/seeds/oil-linux-x64 build ../oil/bootstrap/oil.oil -o oil
./oil build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil examples/console.oil -o crude
./crude tree
./crude tree tab press
./crude png tap 350 240 > console.png
```

Use [Oil b62f89f](https://github.com/nearbycoder/oil/tree/b62f89f/bootstrap)
or a compatible newer seed. See its verification and provenance notes before
running a prebuilt compiler. Output binary paths must be new.

## Input, services and views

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
It checks the tree and PNG against checked-in outputs and compares equivalent
keyboard and pointer actions. Set `OIL` to override the compiler path.
An optional `QEMU_AARCH64` executable enables ARM64 comparisons on x64.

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

## Performance notes

The original renderer issued one syscall per byte. Packing writes in
4096-byte chunks reduced median file output from 614.62 ms to 66.72 ms
on one Linux x64 machine. The test alternated two executables for nine
measured runs each after a warmup. Every PNG matched the fixture.
These timings include process startup, drawing and encoding. They are
not a display frame rate.

## Scope

[Rune](https://github.com/anomalyco/rune) inspired the headless workflow.
Crude currently has a pixel font for a limited ASCII alphabet, vertical
layout, switches a single-selection list and a synchronous software renderer. It stores one RGB
surface at a time, at most 2048 by 2016 pixels. Its PNG encoder uses
uncompressed DEFLATE blocks. Native windows, OS accessibility bridges,
Unicode shaping, animation and GPU backends remain future work.

MIT licensed.
