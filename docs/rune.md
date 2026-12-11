# Rune compatibility

Crude targets observable behavior in [Rune at d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd).
The reference is pinned so a change on Rune's development branch does
not silently change the target. Crude uses freestanding Oil throughout.
The checks below compare Crude runs across inputs and CPU architectures.
They do not establish pixel equality with Rune.

## What the tests exercise

| Behavior | Evidence in Crude |
|---|---|
| Switches, focus traversal, coordinate hits, permission checks | [Logic tests](../tests/logic.oil) and the [console snapshot](../examples/console.png) |
| List focus independent of selection, idempotent commit | [List replay](../tests/list.json) |
| Arrow and page steps, end limits, numeric actions, right-to-left input, mixed values, disabled rows | [Slider tests](../tests/slider.oil) based on [Rune's slider cases](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/slider/tests.rs) |
| Drag offsets, capture, cancellation, minimum gaps and live handle bounds | [Slider implementation](../src/slider.oil) and [accessibility fixture](../tests/slider-a11y.json) |
| Deterministic tree, PNG and RGB24 output | [Verification script](../tests/verify.sh) on Linux x64 and ARM64 |
| Stable control keys, timed input and mid-drag snapshots | [Playback script](../examples/playback.json) and [bounded reader](../src/script.oil) for a subset of [Rune's script events](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/tooling/script.rs) |
| Local X11 input, exposure, focus loss, resize, close and pixel presentation | [Window tests](../tests/window.sh) send events and read the resulting frames back on a private X server, including a [resize during a drag](../tests/x11.oil) compared with headless `--size` |

The integer API requires valid initial bounds and a positive aligned step.
It rejects off-grid initial values. Rune also supports continuous and
fractional numbers, normalization of invalid ranges and custom callbacks.
Crude's accessibility JSON is a headless inspection format. It uses
explicit control keys or falls back to column indices. Bounds describe
a row. Custom value text and native accessibility adapters remain open.

## Remaining work

Follow the [architecture](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/ARCHITECTURE.md),
[component catalog](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/README.md)
and [headless tools](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/README.md#agent-tooling)
when adding comparisons. Each area needs a runnable example and an
observable check before it can be counted as working.

| Area | Next checks |
|---|---|
| Hosts and input | Add display scaling and multiple windows to the Linux X11 host. Exercise other desktop, mobile and web hosts separately. |
| App model and layout | Preserve keyed state across rebuilds. Test nested row, column, grid, flex, clipping, scrolling and overlays at multiple sizes. |
| Headless tooling | Extend the Playback script subset to scene selection, overlapping gestures, text, traces, multi-frame capture and window selection. |
| Motion, graphics and media | Compare time-based springs, transitions, compositing, gradients, paths, images, effects, video and GPU presentation. |
| Text and accessibility | Shape Unicode, wrap lines, edit and select text, test IME and clipboard input, and inspect native accessibility actions. |
| Components and tooling | Exercise the remaining controls, forms, menus, dialogs, shell, virtualized data views, editors, themes, project scaffolding and live reload. |

## Freestanding Oil dependencies

[Guarded division and remainder](https://github.com/nearbycoder/oil/commit/ee61c8d169657ba2fdbec45c255af8c7179e46ad)
allow runtime step sizes and pixel spans without an unchecked divisor.
The Linux host uses [local streams](https://github.com/nearbycoder/oil/commit/1743ea7)
and [constant-stack loops](https://github.com/nearbycoder/oil/commit/4bd8dcf)
to transfer binary frames and service events until close. Its fixed
workspace currently accepts server setup and key map replies up to 13,000
bytes each. The script parser uses [checked immutable byte snapshots](https://github.com/nearbycoder/oil/commit/93a4ca5)
to pass input names to existing control handlers. Snapshots use
[data output mode](https://github.com/nearbycoder/oil/commit/9289356)
to create new files without execute permission.
Other dependencies tracked in [Oil](https://github.com/nearbycoder/oil/tree/main/bootstrap#crude-integration)
include signed and fractional arithmetic, typed
records and callback values, multiple independent buffers and executable
targets beyond Linux. Integer coordinates, numbered cells, synchronous
effects and a single surface remain the current implementation limits.
