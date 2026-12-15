# Rune compatibility

Crude targets observable behavior in [Rune at d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd).
The reference is pinned so a change on Rune's development branch does
not silently change the target. Crude's UI runs in Oil. The shared desktop
uses system adapters for font and drawing primitives, events and accessibility.
The checks below compare Crude runs across inputs and CPU architectures.
They do not establish pixel equality with Rune.

[The interactive gallery](gallery.md) packages 77 independently testable
examples. Each module documents what it implements and where it differs
from the reference. The gallery is also available as a fixed-size X11 window. Individual scenes can open directly, including a resizable mixer.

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
| Scene discovery, navigation, text, shortcuts and clock sampling | [Gallery tests](../tests/gallery.sh) compare trees and RGB before and after 77 replays and inspect composed scenes |
| [Browser gallery](pages.md) | 80 Oil Wasm modules compared with native trees and RGB. The [material lab](material.md) also checks 12 finishes on two shapes across software, WebGL 2 and WebGPU. |
| Captured gestures and pointer hover | [Input tests](../tests/scene_input.py) exercise 21 drag routes, coordinate translation, cancellation, hover deadlines and name lookup |
| Unicode 17 extended grapheme clusters and UTF-8 editing | [Conformance checks](../tests/grapheme.sh) cover all 766 official break cases and the full property map. [Gallery tests](../tests/gallery.sh) exercise typed and pasted text. |
| Keyed forms and delayed validation | [Team settings](forms.md) rejects stale responses, restores committed values and reports errors to the accessibility tree |
| Reversal, reduced motion and gesture dismissal | [North Head](transition.md) checks blended RGB and compares 10,001 samples with Rune’s pinned ease-in-out curve when `RUNE_EASING` is set |
| Adaptive layout and resize | [Soundcheck](adaptive.md) checks nested clipping, wrapping, retained focus and private X11 readback after reflow |
| Control states, layout, lists, motion and drawing primitives | [Module index](gallery.md#scene-index) links each implementation to its example, tests and limits |
| Text entry, modifier keys and live gallery presentation | [X11 gallery tests](../tests/gallery_x11.oil) exercise the actual window loop on a private display |
| Timed frame strips and pixel crops | [Strip tests](../tests/strip.py) check sampled motion, text, scene changes, padding and cross-target PNGs |
| Persistent JSON-RPC inspection | [Inspector checks](../tests/inspector.py) reconstruct semantic snapshots from deltas and exercise queries, revision guards, virtual time, batched input, cropped PNGs and private Unix sockets |
| Inspecting a visible window | [Live checks](../tests/live.py) drive the inspector and a second X11 client concurrently, compare visible pixels and check partial requests, stalled readers and drag ownership |
| Sampled geometry and RGB changes | [Trace tests](../tests/trace.py) reconstruct element updates and compare counts and bounds with independently sampled frames |
| PNG assets and RGB regression checks | [Decode tests](../tests/image.py) and [pixel comparisons](../tests/pixeldiff.py) check formats, tolerance and outlier bounds |
| Generation-checked accessibility actions and variable-height lists | [Studio](semantics.md) and [Build History](virtuallist.md) use shared state for inspection and painting |

Playback's integer slider API requires valid initial bounds and a positive
aligned step. It rejects off-grid initial values. [Pitch Lab](precision.md)
supports signed millionths and clamps and snaps initial values. [Loop Cut](rangepair.md)
adds a normalized two-thumb range with signed fractional steps, minimum separation
and right-to-left input. Custom callbacks remain open.
Crude's accessibility JSON is a headless inspection format. It uses
explicit control keys or falls back to column indices. Bounds describe
a row. The standalone semantics group supports custom value text. Native accessibility adapters remain open.

## Interaction coverage

Each group below adds five observable behaviors. The component guides
include event sequences and differences from Rune.

| Example | Behaviors |
|---|---|
| [Dialogs](dialog.md) | Move, resize, cancel, non-modal focus, pinned footer scrolling |
| [Menus](menu.md) | Scroll, delayed hover, timed search, right-to-left keys, point opening |
| [Toasts](toast.md) | Hover pause, held pointer pause, refresh pulse, stack motion, dismissal queue |
| [File tree](filetree.md) | Toggle selection, anchored range, hidden selection, thumb drag, timed search |
| [Spreadsheet](spreadsheet.md) | Column identity, header drag, keyboard reorder, vertical thumb, edge scrolling |
| [Time picker](picker.md) | Hour format, AM/PM, digit masks, minute carry, held delete |
| [Segments](segmented.md) | Outside release, hover, delayed hints, interruptible motion, reduced motion |
| [Diffs](diffview.md) | Unified drag, split drag, internal copy, attached reviews, collapse and jump |
| [Code editor](codeedit.md) | Word navigation, directional selection, word deletion, find, bracket matching |
| [Gallery input](../tests/gestures.py) | Fractional wheel, focal zoom, timed scroll, resize, key modifiers |

The [interaction catalog](../tests/interactions.txt) adds five walkthroughs
per module for 30 more components and ten [HiDPI demos](hd.md).
For example, run `out/gallery tree calendar r enter move 270 185` to preview
a range. Every line after a group heading gives a title and the arguments
to append to `out/gallery tree NAME`. The Pages build checks all 200 against
native Oil, including denied actions, final pixels and accessibility trees.

The five shared rendering changes cover proportional outline text,
antialiased primitives, filtered native previews with translated input,
fit and full-size viewing, and PNG export. The [drawing tests](../tests/hd.oil),
[preview comparisons](../tests/hd.py) and [browser checks](../tests/pages-browser.mjs)
exercise these paths. These are Crude features. Only the comparisons below
use Rune as an oracle.

## Reference checks

Run [the comparison suite](../tests/rune.sh) from Crude with a clean
checkout of the pinned Rune revision. It uses Python 3, Git, a Rust
toolchain with edition 2024 support, Cargo and the Oil compiler. Cargo may
need to fetch build dependencies for editor checks. All generated Rust
and Oil executables live in temporary directories.

```sh
git clone https://github.com/anomalyco/rune ../rune
git -C ../rune checkout --detach d14c95174d9eaa414724c7c3fc16035a522790fd
tests/rune.sh ../rune
```

These tests compare individual functions, fixtures and state transitions
from the pinned sources. They do not run the complete Rune renderer. Some
checks isolate the relevant Rust code with test adapters. See the linked
modules for the scope of each comparison.

| Area | Sample evidence |
|---|---|
| [Docking](dock.md), [tabs](tabstrip.md) and [sidebar](sidebar.md) | 400 docking operations, 4,690 drop zones, 80 tab closures, 10,256 tab drag samples and 4,830 sidebar drag samples |
| [Spreadsheets](spreadsheet.md) and [keyed views](keyed.md) | 2,000 navigation events, 1,000 column drops, sort and width decisions, 20 paths and 64 focus recovery cases |
| [Fractional ranges](rangepair.md), [number fields](numberfield.md) and [pickers](picker.md) | 28,858 range results, 1,026 number field cases, 5,760 digit masks and 1,440 clock submissions |
| [Rich text](richtext.md), [code editing](codeedit.md) and [diffs](diffview.md) | 30,000 text and formatting events, 11,763 edits, 157 queries, 77 bracket lookups and 7,200 diff cases |
| [Swipe rows](swiperow.md), [sheets](sheet.md) and [tooltips](tooltip.md) | 30,784 swipe samples, 8,192 sheet releases, 1,200 placements and 1,200 tooltip or card state transitions |
| [Spring motion](springs.md), [layers](fxlayer.md) and [zoom](zoompan.md) | 2,802 spring samples, CPU kernel and shadow comparisons, and 1,000 zoom geometry cases with explicit error tolerances |

## Remaining work

Follow the [architecture](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/ARCHITECTURE.md),
[component catalog](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/README.md)
and [headless tools](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/README.md#agent-tooling)
when adding comparisons. Each area needs a runnable example and an
observable check before it can be counted as working.

| Area | Next checks |
|---|---|
| Hosts and input | Extend the Linux X11 host beyond 1× and 2× to fractional scaling and multiple windows. Exercise other desktop, mobile and web hosts separately. |
| App model and layout | Connect keyed reconciliation to the live gallery. Add fractional layout, intrinsic measurement and nested adaptive overlays. |
| Headless tooling | Unify the scene and Playback scripts. Exercise overlapping gestures, full element tracing, video and multi-window selection. Extend semantic identity beyond the current tree-order fallback. |
| Motion, graphics and media | Compare complete frames directly against Rune. Extend spring-driven transitions and compositing. Add video and native GPU rendering. |
| Text and accessibility | Extend grapheme editing to shaped text, bidirectional runs, IME and system clipboard input. Inspect native accessibility actions. |
| Components and tooling | Extend custom content slots, form adapters, multi-pane shells, rich editing and language services. Extend the [desktop starter](../README.md#start-a-desktop-project) to preserve state across restarts. |

## Freestanding Oil dependencies

Crude builds against the [locked Oil 0.4.2 compiler](../oil.lock).
[The lock and upgrade checks](oil.md) keep the Linux seeds, libraries
and WebAssembly compiler together. The Pages builder compiles a separate
Wasm module for each example. The native build produces one Linux executable
for the complete gallery.

| Crude feature | Oil support |
|---|---|
| Sliders and pointer input | Guarded division and remainder handle runtime steps. The [fixed-point library](https://github.com/nearbycoder/oil/tree/v0.4.2/bootstrap/lib/fixed) represents signed positions in millionths. |
| Desktop host | [Local streams and time](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#local-streams-and-time) support X11 events and a nonblocking inspector connection. Crude reserves 13,000 bytes per setup or key map reply. |
| Scripts and files | [Byte I/O](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#byte-io) provides immutable input snapshots, binary image reads and exclusive file output. Stdout capture lets the inspector return trees and save PNGs separately. |
| Rendering | The [packed pixel arena](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#packed-pixels) holds up to 16,777,216 samples separately from the model. Crude uses it for frame strips and 2× drawing. |
| Browser | The [Wasm runtime](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/targets/wasm/README.md#runtime-checks-and-crude-integration) checks dynamic cell access and supports repeated calls into a scene with persistent state. |

Crude's full desktop gallery targets Linux x64 and ARM64. The browser uses the
same Oil models and painters through WebAssembly. The [Oil platform
matrix](https://github.com/nearbycoder/oil/blob/v0.4.2/docs/platform-bootstrap.md)
describes compiler targets. The [AppKit](macos.md) and [Win32](windows.md)
starters share a timer model. [Shoal](workspace.md) shares the whole
desktop view, event handling, virtual lists and editor across the two OSes. [Terminal apps](terminal.md) support Linux
and Apple silicon. These hosts cover a subset of the desktop gallery.
