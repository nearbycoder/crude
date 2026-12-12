# Studio Week

Plan June 15–19, 2026 in a [five-day calendar](../examples/planner.oil).
The clock uses Chicago daylight time (CDT). Studio, team, client and
personal bookings have distinct colors. The filled card and the summary
below the grid follow the selection. Each command starts with Design crit
selected on Wednesday. Coordinates are local to the 992 × 736 scene.

## Try it

1. **Select a day.** Tap Friday's header or an empty part of its column
   to focus the first booking, Studio retro. Left and Right wrap between
   weekdays. A day emptied by rescheduling stays selectable.

   ```sh
   out/gallery tree planner tap 880 120
   ```

2. **Browse by time.** Use Up and Down to cycle within the day. Tab and
   Shift+Tab visit the whole week in chronological order, including after
   edits. Here Right selects Thursday, Down selects Client review, and
   Tab steps forward to Yoga.

   ```sh
   out/gallery tree planner right down tab
   ```

3. **Inspect a booking.** Tap Lunch run and choose Details. The dialog
   shows the date, time, place and agenda. Tapping the selected card
   again or pressing Enter or Space also opens it. Close with the cross,
   Escape, Enter or a tap outside. Reschedule starts a move directly.

   ```sh
   out/gallery tree planner tap 355 350 tap 700 690
   ```

4. **Reschedule with a preview.** Choose Reschedule or press M. Tap a
   slot, or use Left/Right for days and Up/Down for half-hours. A header
   tap keeps the proposed time. The outline marks the original booking.
   A red preview identifies a conflict and blocks saving. In this
   example Thursday at 11:00 overlaps Photo shoot. Pick 14:30 instead,
   then choose Save move or press Enter. Cancel or Escape discards the
   draft. Undo or Z restores the last saved move, including a drag.

   ```sh
   out/gallery tree planner m right
   out/gallery tree planner tap 850 681 tap 700 120 tap 700 500 tap 850 681
   out/gallery tree planner tap 178 180 m right down down down down enter enter
   ```

5. **Drag across days.** Grab Design crit away from its top edge. Drop it
   at the same offset on Thursday to book 14:30–16:00. The preview snaps
   to the nearest half-hour. The last pointer position determines the
   result. Dropping outside the grid or on an occupied slot leaves the
   event in place. Escape also restores the previous selection.

   ```sh
   out/gallery tree planner grab 520 310 move 700 520 release 700 520
   out/gallery tree planner grab 520 310 move 700 520 release 700 310
   out/gallery tree planner grab 520 310 move 700 520 escape
   ```

## Model and scope

Reserve 176 cells within 41000–48999 for the [Oil model](../src/planner.oil).
Initialize with `planner_init(base)`. Add non-overlapping intervals with
`planner_add(base, day, slot, duration)` while browsing. Days are 0–4,
slots are 0–15 starting at 09:00, and duration counts half-hours. A
successful addition returns a stable one-based ID. Zero means invalid
input or a conflict. Adjacent events may touch.

Use `planner_start(base, id)` for the committed offset and
`planner_view(base, id)` for the displayed one. Divide by 16 to get the
day and take the remainder for the slot. Use `planner_select_day`,
`planner_pick`, `planner_place`, `planner_key` and `planner_pointer` for
permission-checked input. The pointer handler takes the hit ID on press,
day under the pointer (5 outside), coordinates and pixels per half-hour.
The tree reports mode, selection, status, accessible controls and bounds.
During a move the selected event also reports its original day and time.

The example fixes one workweek, 09:00–17:00, with 16 sample bookings
and one level of undo. Times clamp to fit each day. Durations are fixed.
There is no editing of titles, recurring events, persistence or calendar
sync. See the [focused tests](../tests/planner.oil) and
[replay](../tests/planner.replay).
