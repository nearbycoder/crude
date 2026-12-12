# Coastal stays

Explore an illustrated Mediterranean coastline, choose dates and guests,
and save a stay. The 992 x 736 scene starts on the Amalfi Coast with June
15 to 19, 2027 selected for two guests. All tap coordinates are local pixels.

## Five walkthroughs

Each command starts fresh. Replace `tree` with `png` and redirect stdout to
a new PNG file to see the same state.

1. **Browse destinations.** Tap the right arrow to reach Santorini, then
   press D for Cinque Terre. A goes back. The dots jump directly to each
   coast. Switching coasts preserves the dates and party size.

   ```sh
   out/gallery tree booking tap 126 218 d
   ```

2. **Choose a range.** Tap June 29, advance a month, then tap July 3
   for four nights. The calendar arrows and Page Up / Page Down change
   months. Arrow keys move by a day or week. Enter or Space picks the
   highlighted date. A new pick starts a range. An earlier pick revises
   check-in. Hover over a later date or use the keyboard to preview the
   range. Search becomes available once you confirm check-out.

   ```sh
   out/gallery tree booking tap 138 668 pagedown tap 418 452
   out/gallery tree booking tap 138 668 pagedown move 418 452
   ```

3. **Change the party.** Tab to Guests, press Up twice and tap minus to
   finish with three guests. The stepper accepts one through eight.
   Plus and minus also jump directly to the stepper. Tab cycles between
   the calendar, guests and search.

   ```sh
   out/gallery tree booking tab up up tap 789 535
   ```

4. **Find stays.** Choose Santorini, add a guest and tap Search stays.
   Two properties fit, with four-night totals of $900 and $1,520.
   S also searches. Use Edit trip, Back or Escape to return.

   ```sh
   out/gallery tree booking d tap 893 535 tap 748 628
   ```

5. **Save a shortlist.** Tap the first bookmark, move down to the second
   and press Enter. Return and search again to see both bookmarks.
   Up, Down and Tab move through bookmarks and Edit trip. Activate
   a saved bookmark again to remove it.

   ```sh
   out/gallery tree booking s tap 922 423 down enter back s
   ```

## Model and limits

`booking_init(base)` reserves 15 consecutive cells at a caller-selected
base from 41000 through 48985. Dates in the model count from May 1
(day 1) through September 30 (day 153), 2027. The last day is available
only for check-out. `booking_move` and `booking_page` browse without
committing. `booking_pick` updates the range. `booking_guests` and
`booking_destination` set the other search criteria. `booking_search`
switches views. Use `booking_count` and `booking_id` to enumerate matching
properties, then `booking_save` to toggle a zero-based result row. The
scene stores focus and hover separately at 41015 through 41017. Its JSON
tree uses YYYYMMDD integers and zero for absent dates.

The nine sample properties and USD rates are fictional. Each coast has
one property for each capacity of two, four and eight guests. July and
August arrivals add $40 per night for the whole stay. There are no taxes,
fees, live availability checks, reservations or payments. Bookmarks last
until the scene resets. All artwork and controls are drawn locally in Oil.
