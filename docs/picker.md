# Wake Up

[The picker example](../examples/picker.oil) starts at 07:30. Drag either
wheel up to advance the time, or tap a row. By default the clock uses
24-hour time and both columns wrap independently.
The alarm is a local time selection. It does not schedule a notification.

```sh
out/gallery tree picker right down 2 tap 443 104 5 9 enter up
out/gallery png picker grab 185 210 at 100 move 250 122 at 120 release 250 122 at 190 > glide.png
out/gallery tree picker grab 185 210 move 250 122 escape
out/gallery tree picker h 1 2 0 0 p enter
out/gallery tree picker h 1 1 5 9 p enter r right down
out/gallery tree picker 1 2 3 4 grab 443 250 at 480 release 443 250
```

- `h` or the lower-left switch changes the display cycle. It preserves the
  selected time and discards an unfinished or unsubmitted draft.
- In 12-hour mode, choose AM or PM with `a` or `p`, or tap the corresponding
  half of the period selector below Done. Right from Minutes focuses the
  selector. Up picks AM, Down picks PM and Space toggles it. The hour wheel
  cycles through 01–12 within that period. 12 AM is midnight and 12 PM is
  noon.
- `r` or the Carry switch links the wheels. Crossing from 59 to 00 advances
  an hour, including the period at noon and midnight. Crossing back borrows
  an hour. The example ending in `r right down` moves from 11:59 PM to 12:00 AM.
- Left and Right change columns. Up and Down move one row, Page Up and
  Page Down move five, and Home and End select the first and last enabled
  rows. Increment and decrement step forward and backward. Carry applies
  to relative steps, pages, row taps, drags and flings. Home, End, absolute
  value changes and keypad submissions never carry.
- Type four digits in HH:MM order, including a leading zero. Hours run
  from 00 to 23 or 01 to 12 according to the display cycle.
  The keypad disables impossible continuations. The header shows the
  draft and the wheels retain their selections until Enter or Done. The
  first digit copies the current period. While editing, AM and PM change
  the draft only. Submit validates both rows before committing either one.
  Backspace removes one digit, including across the colon. Delete or
  Escape clears the draft. During a drag, Escape cancels the drag and
  reverses any hour changes.
- Tap the on-screen Delete key to remove one digit. Hold it for 400 ms
  to delete the last digit, then one more every 80 ms. The last example
  leaves `12:__`. Release after a repeat adds no deletion. Moving off
  the key, Escape or pointer cancellation stops further deletions.
- Tab and Shift+Tab (`back`) cycle through the wheels and enabled buttons.
  Arrows move within the pad. Space, Enter or `press` activates the focused
  button. Completing the fourth digit with keypad focus moves focus to Done.
  Tapping a keypad key preserves wheel focus.
- The accessible tree reports the selected time in 24-hour form on the
  root group. Each wheel has a numeric range, padded text, live selection,
  destination, phase and bounds. The two switches report their checked
  states. `alarm-period` appears only in 12-hour mode. The keypad group exposes
  the draft and thirteen buttons with stable keys, labels, focus, disabled
  states and bounds. Delete reports pressed and repeating states.
  The model supports setting a numeric value through
  `picker_set`. The gallery CLI uses keys and taps for this scene.

## Using the model

[The Oil module](../src/picker.oil) needs only the helpers in
[surface.oil](../src/surface.oil). Reserve separate ranges within
41000–48999. The example uses 41000–41163 for the wheels, 41200–41207
for entry, 41210–41213 for scene state and 41214–41216 for Delete repeat.
Painting needs no scratch cells.

```oil
picker_init(41000, 2);
picker_configure(41000, 0, 24, 7, true, 44, 5);
picker_configure(41000, 1, 60, 30, true, 44, 5);
let minutes = picker_column(41000, 1);
let set = picker_set(minutes, picker_row(45), true, 0, true);
let changed = picker_motion(minutes, 32);
picker_pad_init(41200, 4, 0, false, false);
let typed = picker_time_key(41000, 41200, "2", true);
```

Reserve `picker_slots(count)` cells for 1–64 columns. Configure each with
`picker_configure(base, column, rows, initial, looping, pitch, page)`.
Use 0–64 rows, a zero-based index (0 for an empty wheel), 1–2048 pixels
per row and a page of 1–255 rows. Configure only outside capture. Invalid
construction faults. Use `picker_column(base, column)` to get a wheel
address `p`. Map row indices to application values and labels in the caller.

- `picker_disable(p, i, disabled)` changes an idle wheel. Disabling the
  selected row chooses the nearest enabled row. Empty or fully disabled
  columns have selection 512. `picker_nearest(p, x)` breaks ties toward the
  smaller index, including across the seam. `picker_step(p, n, forward)`
  first moves by n positions, then scans in that direction past disabled
  rows. Neither query mutates state.
- `picker_key(base, key, allowed)` handles wheel navigation.
  `picker_set(p, x, animate, ms, allowed)` snaps or glides along the shortest
  arc. Offsets use millionths of a row biased by `picker_zero()`.
  `picker_row(i)` encodes an integral index. `picker_offset(p)`,
  `picker_selected(p)`, `picker_target(p)` and `picker_phase(p)` expose the
  visual offset, live row, destination and phase (0 idle, 1 dragging,
  2 settling).
- `picker_begin(base, column, y, ms, allowed)` captures one wheel.
  `picker_drag(base, phase, y, ms, animate, allowed)` accepts `move`, `up`
  and `cancel`. Use y coordinates from 0 to 65535 and nondecreasing
  absolute milliseconds. Cancel restores the starting position, selection
  and focus and stops motion. Release returns the landing index. Advance
  each moving wheel with `picker_motion(p, ms)` before handling input.
  It reports a repaint through the final frame.
- A numeric draft takes `4 + limit` cells. Call
  `picker_pad_init(pad, limit, separator, negative, leading_zero)` with
  1–64 characters and separator 0 (off), 46 (period) or 44 (comma).
  `picker_pad_key(pad, key, allowed)` edits digits, toggles a leading minus,
  prevents duplicate separators and handles backspace, clear and submit.
  Read `cell(pad)` characters with `picker_pad_byte(pad, i)`.
  For HH:MM use a fresh unsigned four-digit draft with the two columns
  above, `picker_time_digit(pad, digit)` for availability and
  `picker_time_key(base, pad, key, allowed)` for editing and atomic submit.
  Successful edits return 0 unchanged, 1 changed, 2 complete, 3 cleared
  or 4 submitted.
- `picker_time_cycle(base, pad, twelve, allowed)` switches a configured
  clock and draft together. For hour wheel `h`, read `picker_hour(h)` for
  the canonical 0–23 hour. In 12-hour mode, row indices 0–11 represent
  hours 01–12. Disabled rows stay attached to their canonical hours.
  `picker_period(base, pad, pm, allowed)` sets the active period and
  `picker_pm(h, pad)` reads it. `picker_time_ready(base, pad)` checks Done.
- `picker_rollover(base, enabled, allowed)` links or unlinks the looping
  60-row minute wheel. The model counts turns using unwrapped row positions,
  skips disabled hours and updates the period as the live minute changes.
  Starting an hour drag stops a linked minute glide at its live row.
- Reserve three cells at `r` for `picker_hold_begin(r, ms)`. Dispatch
  `picker_hold_tick(r, ms)` backspaces, limited by the remaining draft.
  Times are absolute milliseconds. `picker_hold_cancel(r)` suppresses
  repeats and the release tap. `picker_hold_end(r)` resets capture and
  returns true if a release on the key should delete one digit.
- Input returns `err(1)` on denial before any writes, or on activation of
  a disabled button. A miss, unavailable row or rejected digit returns
  `err(2)`. An unsupported event or conflicting capture returns `err(3)`.
  Scene pointer down outside the wheels and Delete returns `err(2)` for
  tap routing.

## Reference and limits

The model follows Rune's [wheel math](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/wheel_picker/math.rs),
[settling state](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/wheel_picker/state.rs)
and [numeric edits](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/number_pad/entry.rs).
The drag uses cumulative displacement with rubber-band resistance on
clamped wheels. Speed comes from the last changed y sample, capped at
1,000 rows/s and discarded after 100 ms at rest. Same-time samples give
zero speed. Above or at 0.6 rows/s, release projects speed divided by 5.5,
up to 40 rows either way. Animated release preserves full turns.

The fixed-point critical spring uses a 280 ms natural period, settling
within 0.002 rows and 0.02 rows/s or after one second. It samples elapsed
time from release directly. Rune caps integration steps at 100 ms and uses
host velocity. Sparse input or long pauses can give different frames.
Live motion here always reports the nearest enabled row. Rune rounds the
live row during settling.

The clock follows Rune's [TimeWheel](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/wheel_picker/time.rs)
and [time keypad](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/number_pad/time.rs)
for one-minute steps without date, seconds or time bounds. Crude uses a
two-part period selector in place of a third scrolling column. Rune's
minute setter checks the two endpoints. Crude uses the direction and
distance travelled for pages and dragging, like Rune's relative minute
stepper. Disabled rows are checked at submit, while digit masks enforce
clock syntax.

The scene opts into Rune's [Backspace repeat](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/number_pad/state.rs).
Rune defaults to long-press clear. Both cap bursts at 32. After a larger
jump Crude keeps the original press as the timing origin, while Rune
reschedules from the current tick. The four-digit draft empties within
one such burst. There are no host timers, haptics, precise trackpad
events, label typeahead, multi-character separators or native accessibility
bridge in this example.

[Oil tests](../tests/picker.oil) exercise the model, denial, capture,
painting and [replay](../tests/picker.replay). For a separate comparison
with Rust installed, set `OIL` to the seed and run the following command
with a checkout of Rune at d14c951.

```sh
python3 tests/picker-compare.py /path/to/rune
```

[The comparison](../tests/picker-compare.py) compiles Rune's math, time
helpers and selected state methods in a temporary directory. It compares
5,760 digit masks and all 1,440 minute-precision 12-hour submissions. It checks
162 nearest-row cases, 80 steps and eight fling destinations exactly,
then compares 40 samples per fling at 16 ms intervals with a tolerance
of 20 millionths of a row. The measured maximum error on x64 was four
millionths of a row. This comparison covers those inputs only.
