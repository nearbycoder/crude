# Toast notifications

The [Field Log example](../examples/toast.oil) overlays trail camera events
on a landscape. Use Enter (`press`) or **+ EVENT** to add the next event.
Tab or a tap on a card toggles expansion, which pauses every timer. Escape
collapses the stack or, when collapsed, dismisses the front toast. Tap **X**
to dismiss any exposed card. The battery alert persists until dismissed.

The [replay](../tests/toast.replay) advances to 2.5 seconds, adds a sync
notice, expands the stack and closes the photo notice. At 8 seconds, the
GPS timer still has 6.5 seconds remaining. The [logic tests](../tests/toast.oil)
also exercise simultaneous deadlines, stale IDs and hit boundaries.

## Using the stack

- Reserve `toast_cells()` (517) consecutive cells within 41000–48999.
  Call `toast_init(base)` once per independent stack.
- `toast_show(base, key, title, description, ms, alert)` returns a positive
  ID. A matching numeric key at the front refreshes the same ID and timer.
  A buried match moves to the front with a fresh ID. Use duration zero for
  persistent messages or up to 4,294,967,295 ms for timed ones.
- Use `toast_count(base)` and query a valid zero-based rank, newest first,
  with `toast_id`, `toast_key`, `toast_duration` or `toast_remaining`.
  `toast_dismiss(base, id)` removes that ID. Zero clears the stack.
- Call `toast_tick(base, ms)` with absolute elapsed milliseconds before
  timed input, including while paused. It ignores repeated and older samples
  and reports whether to repaint. Hidden entries age too. Both
  `toast_expand(base, bool)` and `toast_pause(base, bool)` suspend timers.
  Resume requires both flags clear. Dismissing down to one collapses the stack.
- Use the same left and bottom edges for `toast_paint(base, x, bottom)`,
  `toast_tap(base, x, bottom, px, py, allowed)` and `toast_tree(base, x, bottom)`.
  Reserve 320 × 216 pixels. The JSON region marks hidden content, persistent
  timers with `null`, polite status messages and assertive alerts.

The stack accepts eight entries and shows up to three. Titles take 1–19
bytes and descriptions 0–38. Both accept ASCII letters, digits, spaces and
`+ - . / :`. Errors cover denied taps (1), misses (2), invalid content or
duration (3), and exhausted capacity or 32-bit IDs (4).

The behavior follows [Rune's stack](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/toast.rs)
and [countdown and live region options](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/overlays/toast/mod.rs).
Crude uses fixed-height cards, explicit expansion and exact integer deadlines.
Hover, held pointer tracking, animated transitions, pulses and callbacks are omitted.
