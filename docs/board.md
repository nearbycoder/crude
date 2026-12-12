# Studio board

A light, 992 × 736 Kanban board for a design studio. The portraits, covers,
status marks and calendar icons are drawn in Oil. The column counts reflect
the current filters. The completion meter always counts all nine tasks.

## Five walkthroughs

Each command starts with a fresh board. Replace `tree` with `png` and
redirect stdout to a file to see the result.

1. **Move work into progress.** Drag Bloom packaging to the middle column.
   The purple line previews a gap. Release to place the card between
   Landing page review and Orbit motion study. Escape or release outside
   the board to abandon a drag.

   ```sh
   out/gallery tree board grab 85 240 move 466 390 release 466 390
   ```

2. **Reorder a column.** Lift the first card with M, move it down twice
   and press Enter. Bloom packaging now follows Studio business cards.
   Use Tab or Shift+Tab to step through visible cards, or Left and Right
   to jump between nonempty stacks. While lifted, Left and Right change
   status and Up and Down change the insertion row. Scripted `space`
   also lifts a card. Use M on hosts that map Space and Enter to `press`.

   ```sh
   out/gallery tree board m down down enter
   ```

3. **Hand off a task.** Choose Lanes or press L to group by assignee.
   Drag into another person's row, or use Page Up and Page Down while
   lifted. This example moves Bloom packaging to the end of Leo's
   In progress stack. Switch back to Board to see the updated portrait.

   ```sh
   out/gallery tree board tap 750 44 space right pagedown down enter
   ```

4. **Combine filters.** Hover over a portrait to identify it. Click Leo
   or press 2, then open Filter and choose Digital. Only Checkout
   wireframes and Landing page review remain. Keys 1 to 3 toggle people.
   F opens the tag list, Up and Down navigate it and Enter applies the tag.
   Choose All tags to keep just the owner filter. Escape closes an open
   control, then clears both filters on the idle board.

   ```sh
   out/gallery tree board tap 490 44 tap 888 44 tap 780 187
   ```

5. **Edit a card.** Click Bloom packaging or press Enter. Choose Done,
   Leo and Print, then Save. The completion count rises to four. In the
   editor, Up and Down choose a field, Left and Right change the draft,
   Enter saves and Escape or Cancel discards all three changes.

   ```sh
   out/gallery tree board tap 100 240 tap 677 270 tap 447 350 tap 523 440 tap 680 531
   ```

## Model and limits

[The model](../src/board.oil) owns cells 41000–41049. Call `board_init(n)`
for one to nine stable IDs, then seed each with `board_fields(id, status,
owner, tag)`. Status and owner range from 0 to 2, tag from 0 to 3.
`board_filter(owner, tag, allowed)` accepts 3 for everyone and 4 for all
tags. `board_group(lanes, allowed)` toggles grouping by owner.
`board_edit` updates three fields together. `board_move(id, stack,
row, allowed)` counts visible rows after removing the source. A stack is
the status index in Board view or three times the owner index plus the
status in Lanes. `board_at` and `board_count` accept a card ID to exclude
or 9 for none. A missing ID is 9. A successful move returns the ID, or
512 if unchanged. Denied input returns error 1.

[The scene](../examples/board.oil) stores input and geometry in cells
41100–41143. It fits dense stacks by dropping covers and then using compact
rows. Open a compact card to see its full details. Reordering preserves
the relative order of hidden tasks. With an owner filter active, only that
owner's lane accepts drops. The task set, dates, titles, people and tag
names are fixed. Changes last until the scene is reset. There is no
network sync or persistent storage.
