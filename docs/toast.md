# Toast notifications

The [Field Log example](../examples/toast.oil) overlays trail camera events
on a landscape. Enter (`press`) or **+ EVENT** adds the next reading. **R**
refreshes the front toast and pulses its border. **M** toggles reduced motion.
The battery alert persists until dismissed.

Hover over a card or peek to expand the stack and pause all countdowns.
Move between cards across the gaps, or hold a press and drag outside.
Release outside or leave to resume. Press and release on the same **X** to
dismiss that toast. Escape cancels a held press. Otherwise Escape collapses
the stack or dismisses the front toast when collapsed. Tab or a scripted
card tap toggles expansion immediately.

Try these commands after [building the gallery](gallery.md).

```sh
out/gallery tree toast at 1000 move 220 280 at 7000 pointer-leave at 7500
out/gallery tree toast grab 440 288 move 20 20 at 6000 release 20 20 at 7000
out/gallery tree toast grab 440 288 at 6000 escape
out/gallery png toast move 220 280 at 56 > out/opening.png
out/gallery png toast r at 100 > out/refresh.png
out/gallery tree toast m move 220 280 grab 440 212 release 440 212
```

The first command leaves 3.5 seconds on the photo timer. The last one
closes GPS (ID 2). The footer shows the latest reason and ID. The tree
also reports `dismissalCount` and, after a dismissal, `lastDismissal`.
The original [replay](../tests/toast.replay) still leaves 6.5 seconds on
GPS after closing the photo at 2.5 seconds.

## Using the stack

- Reserve `toast_cells()` (560) consecutive cells within 41000–48999.
  Call `toast_init(base)` once per independent stack.
- `toast_show(base, key, title, description, ms, alert)` returns a positive
  ID. A matching front key refreshes the same ID, resets the timer and
  restarts a 400 ms pulse. A buried match moves to the front with a fresh
  ID. Use duration zero for persistent messages or up to 4,294,967,295 ms
  for timed ones.
- Query `toast_count(base)` and a valid zero-based rank, newest first,
  with `toast_id`, `toast_key`, `toast_duration` or `toast_remaining`.
  `toast_dismiss(base, id)` removes that ID. Zero clears the stack.
- Call `toast_tick(base, ms)` with absolute elapsed milliseconds before
  timed input, including while paused. It ignores repeated and older samples
  and reports whether to repaint. Hidden entries age too. The animation
  clock continues while countdowns are paused.
- `toast_pause(base, bool)`, `toast_expand(base, bool)`, hover and capture
  each suspend timers. All must clear before countdowns resume. Dismissing
  down to one clears expansion and hover. A held press lasts until release
  or cancellation. New arrivals inherit the current pause.
- Use the same left and bottom edges for `toast_paint(base, x, bottom)`,
  `toast_tap(base, x, bottom, px, py, allowed)` and `toast_tree(base, x, bottom)`.
  Reserve 320 × 216 pixels. The JSON region marks hidden content, persistent
  timers with `null`, polite status messages and assertive alerts.

## Pointer input and motion

Send uncaptured motion to `toast_hover(base, x, bottom, px, py, inside)`
with `inside = false` on window exit. It returns whether expansion changed.
Use `toast_pointer(base, x, bottom, phase, px, py, allowed)` for `down`,
`move`, `up` and `cancel`. A successful down captures the hit ID. Forward
all further phases even outside. An inside release maintains hover.
Cancellation clears pointer state without activating a button. A missed
down returns `err(2)` so the host can try another target.

Pointer expansion and collapse follow Rune's 280 ms cubic Bézier curve
(0.2, 0, 0, 1). Reversals start at the current pixel. Bounds, hit tests
and paint follow the moving cards. Only fully exposed cards have close
targets. `toast_reduced_motion(base, true)` settles motion immediately
and suppresses pulses. Read `toast_hovered`, `toast_held`, `toast_expanded`,
`toast_paused`, `toast_reduced` and `toast_pulse_ms` with the stack base.

## Consuming dismissals

Drain after input and ticks, including ticks that skip repaint. For each
of `toast_event_count(base)` entries, read `toast_event_reason(base)`
then call `toast_take_event(base)` once for `ok(id)`. An empty queue gives
reason zero and `err(2)`. The [demo consumer](../examples/toast.oil)
records the last event and total count independently of rendering.

| Reason | Source |
|---|---|
| `toast_timeout()` (1) | Timer expired |
| `toast_close()` (2) | Close button |
| `toast_escape()` (3) | Demo Escape dismissal |
| `toast_programmatic()` (4) | Explicit ID dismissal |
| `toast_clear()` (5) | Clear all, one event per ID |

Events follow operation order. A single tick or clear emits oldest first,
including hidden entries. Refresh, promotion, missed and denied actions
emit nothing. Each stack keeps the last 16 unread events. An overflow
discards the oldest and increments `toast_event_lost(base)` until reset.

The stack accepts eight entries and shows up to three. Titles take 1–19
bytes and descriptions 0–38. Both accept ASCII letters, digits, spaces and
`+ - . / :`. Errors cover denied input (1), misses (2), invalid content,
duration or phase (3), and exhausted capacity or 32-bit IDs (4).

The [logic tests](../tests/toast.oil) cover overlapping pauses, stale IDs,
motion, pulses and event order. The behavior follows
[Rune's stack](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/toast.rs)
and [countdown and live region options](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/toast/mod.rs).
Crude uses fixed-height cards, exact integer deadlines, immediate explicit
expansion, and a queue for dismissal notifications.

For an optional comparison of timers, capture, IDs, pulses and expiration
order, set `OIL` to the host compiler and run
`python3 tests/toast-reference.py /path/to/rune-d14c951`. The
[comparison](../tests/toast-reference.py) compiles the stack and effect
types from a trusted local checkout with `rustc` in a temporary directory.
