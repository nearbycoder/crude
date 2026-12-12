# Departure

Start on January 31, 2024 with the month focused. Press Up to switch to
February 29. The bottom line shows the last committed departure in 24-hour
time. The [replay](../tests/datetime.replay) switches to the 24-hour clock,
focuses the hour, types 143045 and commits February 29 at 14:30:45.

```sh
out/gallery tree datetime up tap 430 32 tap 45 214 1 4 3 0 4 5 enter
out/gallery png datetime left 1 9 9 9 > out/early.png
out/gallery tree datetime left 1 9 9 9 escape
```

The [example](../examples/datetime.oil) accepts departures from 2000 through
2099. A coral highlight marks an out-of-range draft. Enter clamps it to the
nearest endpoint. Escape restores the saved slots. Clearing a segment leaves
an incomplete departure that can be committed as empty.

| Input | Behavior |
|---|---|
| Tap a segment, Left, Right | Focus a segment. Arrows stop at either end. |
| Tab, Shift+Tab (`back`) | Traverse visible segments. Crossing an end commits and wraps. |
| Digits | Replace the active part. Advance at full width or when another digit would necessarily exceed its maximum. |
| `-`, `/`, Space on a date or `:` on a time | Move to the next segment. |
| Up, Down | Step and commit. Minutes in this example snap to a five-minute grid. |
| Page Up, Page Down | Jump by ten years, three months, seven days, three hours or a grid of at least ten minutes or seconds. |
| Home, End | Set the segment to its low or high limit and commit. |
| Backspace, Delete | Clear the segment. |
| A, P, Space on AM/PM | Set AM, set PM or toggle the period. |
| H or tap 12H / 24H | Change the clock display, preserving the canonical hour. |
| Enter or `press`, Escape | Commit or cancel the draft. |

## Model

Build [datetime.oil](../src/datetime.oil) after the normal gallery base.
The model has no clock, renderer or calendar scene dependency. This runs
the [standalone tests](../tests/datetime.oil) in Bash with a fresh output path.

```sh
d=$(mktemp -d)
"${OIL:-../oil/bootstrap/seeds/oil-linux-x64}" build \
  src/{surface,text,png,ui,widgets,list,slider,datetime}.oil \
  examples/datetime.oil tests/datetime.oil -o "$d/test"
"$d/test"
```

Civil dates are unsigned `YYYYMMDD` integers. Local date-times are
`YYYYMMDDhhmmss` with a 24-hour clock. Zero is absent or invalid.
`datetime_date(year, month, day)` and `datetime_local(date, hour, minute, second)`
validate Gregorian years 1–9999, hours 0–23 and minutes and seconds 0–59.
`datetime_weekday(date)` returns Sunday 0 through Saturday 6, or 7 for invalid
input. `datetime_add_days`, `datetime_add_months` and `datetime_add_years`
take a date, unsigned magnitude and a boolean for subtraction. Month and
year shifts clamp to the last valid day. `datetime_add_seconds` takes a full
date-time and carries across midnight. These functions return zero on
overflow. There is no time zone, daylight-saving adjustment or leap second.

Reserve `datetime_cells()` consecutive cells (31) within 41000–48999 for
each model. Initialize it before querying its state.

```oil
let b = 41000;
ensure(datetime_init(b, 20240131140730, 0, 0, true), "departure");
ensure(datetime_format(b, 0, 12, true, 5, 1), "format");
let focused = datetime_select(b, 2, true);
let stepped = datetime_key(b, "up", true);
ensure(datetime_committed(b) == 20240229140730, "leap day");
```

- `datetime_init(base, value, min, max, allow_empty)` starts idle in YMD,
  24-hour mode with seconds hidden. Zero bounds are open. A reversed
  maximum becomes the minimum. Invalid civil input or storage returns
  false without changing the model. `datetime_set_value(base, value)`
  replaces the baseline and clears typing, preserving configuration and
  focus. Host-supplied values are checked for civil validity. Editing
  bounds apply during edits and commit.
- `datetime_format(base, order, cycle, seconds, minute_step, second_step)`
  accepts YMD (0), MDY (1) or DMY (2), cycle 12 or 24 and a boolean for
  seconds. Steps clamp to 1–59. Hiding an active segment moves focus to
  minutes. `datetime_options(base, read_only, rtl)` can restrict editing
  while permitting navigation and reverse the horizontal arrows.
- Segment IDs 1–7 identify year, month, day, hour, minute, second and
  period. Iterate positions 1 through `datetime_count(base)` with
  `datetime_segment(base, position)`. `datetime_display(base, id)`
  includes the typing buffer and uses 10000 for empty and 0/1 for AM/PM.
  `datetime_min` and `datetime_max` give the natural segment limits.
- `datetime_select(base, id, allowed)` focuses a visible segment. ID 0
  blurs the field and commits an editable draft. `datetime_key(base, key,
  allowed)` handles the table above except for the scene's clock switch.
  `datetime_set(base, id, number, allowed)` sets and commits a numeric
  segment. Use increment/decrement or period keys for AM/PM. Success
  carries the focused ID. Denial (1), a focus or tap miss (2) and invalid
  input (3) leave the model unchanged.
- `datetime_focus`, `datetime_digits`, `datetime_draft`, `datetime_invalid`,
  `datetime_value` and `datetime_committed` take the base. A complete,
  in-range edit updates the accepted value immediately. An out-of-range
  draft leaves it intact. A leading zero below a segment minimum waits
  for the next digit. In 12-hour mode 00 becomes 12. When empty is
  disallowed, clearing resets parts to defaults, including year 2026.
  An incomplete required commit restores the accepted value if present.

## Reference and scope

The model follows Rune's [combined field state](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/date_time/dt_state.rs)
and [segment machine](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/date_time/machine.rs).
Unbounded steps wrap within a segment except for year. In 12-hour mode
they preserve AM/PM. With either bound, steps clamp and hours step in
24-hour space. A cleared day stepped from a bound can inherit 31 in a
short month, leaving the date incomplete until corrected. The scene's
spinbutton ranges report unit steps as in Rune, even for a coarser
keyboard grid.

Escape rollback, the explicit saved snapshot, clock switch and Tab wrap
are Crude choices. The Oil API exposes state directly. This increment
covers the combined field with English labels and integer set actions.
It omits locale lookup, string parsing, picker popovers, range selection,
framework callbacks and native accessibility bridges.
