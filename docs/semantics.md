# Keyed accessibility actions

[Studio](../examples/semantics.oil) drives a switch, volume slider, disabled
limiter and reset button from one [Oil semantics group](../src/semantics.oil).
The group supplies both the inspection tree and the values and focus for
Crude's renderer. Use the [locked compiler](../README.md#build) from the
repository root with a new output path.

```sh
./oil build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/slider.oil src/semantics.oil examples/semantics.oil examples/studio.oil -o studio
./studio a11y
./studio a11y tab click monitor set-value volume 42 increment volume tab
./studio png tab click monitor set-value volume 42 increment volume tab > studio.png
./studio a11y set-value volume 80 click reset
```

The middle two replays turn monitoring off, round 42 to 40, step to 45 and
focus volume. Compare the [expected JSON](../tests/semantics.json). The last
replay restores 25 through the application's button handler. Each invocation
starts fresh. A missing key, malformed action or attempt to change the
disabled limiter exits 2 before writing output.

The [gallery](gallery.md) also exposes Studio in a compact layout.
Run `out/gallery tree semantics press tap 208 162 right` to turn off the
monitor, set volume to 40 and increment it to 45. Use Tab or Shift+Tab to
change focus. Arrows adjust volume, Home and End select limits, and Enter
activates the switch or reset. The gallery starts with monitor focus.
The [standalone driver](../examples/studio.oil) starts without focus and
accepts named accessibility actions directly.

## Using the group

Build `src/surface.oil` before `src/semantics.oil` for the arithmetic and cell
helpers. A surface or window is optional. All offsets refer to Oil cells.

1. Reserve `semantics_words(capacity)` contiguous cells at a caller-chosen
   `base` disjoint from other allocations. This is `4 + 269 * capacity` cells
   for positive capacity. Studio places five entries just beyond its fixed
   496 × 412 surface in cells 269888 through 271236 inclusive. The library
   reserves no global cells and consumes no immutable string arena space.
2. Call `semantics_init(base, capacity, generation)`. A rebuild clears the
   group and focus. Supply a fresh nonzero 32-bit generation on every
   rebuild so previous numeric requests expire. Restore any application
   state you want to retain through the constructors.
3. Give each entry its own **nonzero 32-bit ID and unique key** within the
   group. Keep the same pair when you move or relabel that entry. IDs are
   independent of array position. The nonempty key and name allow 63 and
   127 bytes respectively. Strings are NUL-free UTF-8. Keys compare exactly,
   including case. Names can repeat. Invalid construction or configuration
   stops the program with status 2.
4. Use `semantics_control(base, id, key, role, name, state, disabled)` or
   `semantics_slider(base, id, key, name, min, max, step, value, disabled)`.
   The following actions apply when enabled.

| Role | Initial state | Actions and effects |
| --- | --- | --- |
| `label` | 0 | Static name |
| `button` | 0 | `focus`, `click`. Handle a successful click by ID in the caller |
| `switch` | 0 off, 1 on | `focus`, `click` to toggle |
| `checkbox` | 0 unchecked, 1 checked, 2 mixed | `focus`, `click` to toggle or resolve mixed to checked |
| `option` | 0 unselected, 1 selected | `focus`, `click` to select exactly this option. All options in the group share one selection |
| `slider` | Unsigned integer on the step grid | `focus`, `increment`, `decrement`, `set-value` |

The table uses author-facing role names. Following [Rune's inspection
names](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/a11y/roles.rs),
the JSON spells `checkbox` as `check-box` and `option` as `list-box-option`.
The other four names are the same in both places.

Call `semantics_action(base, key, action, value, allowed)` for a live lookup.
For a saved inspection use `semantics_dispatch(base, generation, id, action, value, allowed)`.
Pass zero for every payload except `set-value`. Match the result before
performing application effects. A success returns `ok(id)`. A rejection
leaves the entire group unchanged.

| Error | Reason |
| --- | --- |
| 1 | Permission denied or control disabled |
| 2 | Target missing or no eligible focus target |
| 3 | Unknown action or unsupported for this role |
| 4 | Unexpected payload or value beyond 4,294,967,295 |
| 5 | Generation mismatch |

Only `focus` and `semantics_tab(base, back, allowed)` move focus. Traversal
wraps and skips labels and disabled controls. Disabling a focused entry with
`semantics_disabled(base, id, true)` clears focus. `semantics_focus(base)`
and `semantics_id(base, key)` return zero for no focus or a missing key.
Read a known entry with `semantics_value(base, id)`. Change its accessible
name with `semantics_label(base, id, name)` and its optional rectangle with
`semantics_bounds(base, id, x, y, width, height)`.

Sliders require 32-bit unsigned bounds with minimum below maximum. A positive
step must divide the span and the initial offset from minimum. Actions clamp
and snap to the nearest step, rounding ties upward. The owner can replace
all four numbers with `semantics_set_range(base, id, min, max, step, value)`
without changing focus or generation. `semantics_mixed(base, id)` reports
`[null, min, max, step]` and “Mixed” while keeping the underlying value for
stepping. `semantics_value_text(base, id, text)` supplies up to 63 bytes of
display text. Changing the number, resolving mixed or replacing the range
clears that text. Call `semantics_dump(base)` to write one JSON line.

## Observable scope against Rune

The comparison targets [Rune d14c951](https://github.com/anomalyco/rune/tree/d14c95174d9eaa414724c7c3fc16035a522790fd).
These fixtures execute Crude and compare specific behavior with the pinned
source and test cases. They do not run Rune or an OS accessibility service.

| Rune reference | Crude evidence and limits |
| --- | --- |
| [Inspection fields and action order](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/a11y/dump.rs) | The fixture uses `key`, `role`, `name`, optional `states`, `actions`, `range`, `value` and `bounds`. Crude adds numeric IDs and a group generation. It has one flat group, explicit labels and caller-supplied integer bounds. There is no name inference, text shaping, redaction or nested relationship resolution. |
| [Action routing](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/a11y/actions.rs) and [node construction](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/a11y/node.rs) | Tests try each action on every Studio entry and compare admission with the advertised list. Disabled entries expose no actions. Crude dispatches synchronously. It lacks focusable disabled controls, modal filtering, custom actions, text and scroll operations. |
| [Action generations](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/a11y/semantic.rs) | A saved numeric request survives relabeling and fails after a generation change. Crude compares a single caller-supplied generation for equality. It has no retained mounts, adapter queues or incremental revision history. |
| [Headless slider cases](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/slider/tests.rs) | The Oil tests cover 42 → 40 → 45 → 40, mixed values, disabled dispatch, limits and updated bounds. This group supports a single integer step per slider. Fractional values and automatic coupling of two handles are outside its scope. |

## Verification

Run [tests/semantics.sh](../tests/semantics.sh) with Bash and Python 3.
Only the tests use Python's standard library to parse JSON, replay requests
and inspect pixels. [Oil checks](../tests/semantics.oil) cover duplicate
identities, rejection without mutation, range arithmetic, independent groups,
workspace boundaries, focus and escaped strings. On x64, set `QEMU_AARCH64`
to also exercise ARM64 and compare JSON and PNG bytes. Optionally supply
`OIL_ARM64` to compare ARM64 executables built independently by both seeds.

```sh
OIL="$PWD/oil" OIL_HOME="$PWD/out/toolchain" \
OIL_ARM64="$PWD/out/toolchain/bootstrap/seeds/oil-linux-arm64" \
QEMU_AARCH64=/usr/bin/qemu-aarch64 tests/semantics.sh
```
