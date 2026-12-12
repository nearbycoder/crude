# Combobox

The [airport example](../examples/combo.oil) opens on Tokyo Haneda. Type
`s f` as two keys to find San Francisco by airport code. Press Enter or
tap the first result to see the selected route. London Heathrow is disabled.
The example data is illustrative.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree combo s f
out/gallery png combo s f tap 88 130 > out/route.png
```

## Try multi-select

Press F2 or tap the header button at `300 32` to switch modes. Each command
below starts from the original Tokyo selection.

| Change | Gallery command | Result |
| --- | --- | --- |
| 001 Removable chips | `out/gallery tree combo f2 down enter escape tap 128 74` | Los Angeles remains after removing Tokyo. The list stays closed. |
| 002 Toggle in place | `out/gallery tree combo f2 s f enter enter` | San Francisco toggles on and off. The open list keeps query `sf` and active ID 5. |
| 003 Keyboard removal | `out/gallery tree combo f2 s f enter backspace backspace backspace` | The first two deletions empty the query. The third removes San Francisco and leaves Tokyo. |
| 004 Clear all | `out/gallery tree combo f2 s f enter delete` | The selection becomes empty. The search still shows San Francisco. |
| 005 Hide selected | `out/gallery tree combo f2 s f enter f3` | The only matching row disappears. Append `tap 236 74` to remove its chip and restore the row. |

Use `png` in place of `tree` and redirect to a file to see the same state.
The Clear button at `400 74` also clears all choices. The footer button at
`80 340` toggles the F3 filter. Escape closes the list and keeps the choices.

## Using the control

- After `surface`, call `combo_init(base, capacity, x, y, width, rows)`.
  Reserve `combo_cells(capacity)` disjoint cells within 41000–48999.
  `combo_valid(base, capacity)` checks this range for 1–124 options.
  Width must be at least 224 pixels. Allow 46 pixels for the trigger,
  an 8-pixel gap, 40 pixels per visible row and 3 pixels below the list.
- While closed, append options with
  `combo_add(base, label, detail, enabled, chosen)`. It returns false
  without appending on invalid input, including a disabled initial choice
  or a second initial choice in single-select mode. Labels take 1–32
  printable ASCII bytes, details 0–24. The insertion index is the stable option ID.
- Route input through `combo_key(base, key, allowed)`,
  `combo_tap(base, x, y, allowed)`, or
  `combo_pointer(base, x, y, false, allowed)` for hover. Set a whole
  query with `combo_search(base, query, allowed)`. An accessibility
  client can commit a filtered ID with `combo_choose(base, id, allowed)`.
  `combo_disable(base, true)` closes and disables the control.
- Successful events return the active or committed ID, or 512 for none.
  Denial or disabled targets return error 1, misses return 2, and
  malformed keys or query overflow return 3. Errors preserve state.
- Inspect `combo_open`, `combo_selected`, `combo_active`, `combo_matches`,
  `combo_first` and `combo_visible` with the base argument. Use
  `combo_id(base, rank)` to map a filtered rank to an ID.
  `combo_paint(base)` draws over the caller's background.
  `combo_tree(base, name)` emits one JSON line with the committed value,
  query, active descendant and visible listbox rows with bounds.
  Supply a printable ASCII name of 1–80 bytes.

## Multi-select API

- Call `combo_multiple(base, true, allowed)` before adding options to seed
  several choices, or later to keep the current selection as the first chip.
  Passing false keeps the newest remaining choice and turns off hiding.
- Enter, a row tap and `combo_choose` toggle an enabled match. The search stays
  open. Selection order is independent of rank. Use `combo_selection_count(base)`,
  `combo_selection(base, index)` and `combo_is_selected(base, id)` to inspect it.
  `combo_selected(base)` returns the newest remaining ID. Missing IDs use 512.
- `combo_remove(base, id, allowed)` returns the removed ID or error 2 for a
  missing chip. Backspace removes the newest chip only in an open field with
  an empty query. Delete or `combo_clear(base, allowed)` clears all choices
  and returns 512. Removing and clearing preserve the query and open state.
- `combo_hide_selected(base, hide, allowed)` excludes selected IDs from open
  results. Changing this filter or changing the selection while it is on
  highlights the first enabled match. With hiding off, toggles keep the
  current highlight and page. Check `combo_is_multiple` and
  `combo_hides_selected` with the base argument.
- In multi-select mode the tree exposes `multiple`, `hideSelected`, an ordered
  `selected` array and a comma-separated `value` or null. The open listbox
  marks itself `multiselectable` and reports selection independently of the
  active descendant. Visible remove buttons include `chipId` and tap bounds.
  The fixed-height field shows the newest chips that fit, clips each label
  to 13 characters and displays the total. The tree retains every full label.

## Interaction and scope

In single-select mode, `press` or `enter` opens on the current choice, then
commits the active option. Multi-select reopens on the first enabled match.
Tapping the field toggles the list. `escape` cancels filtering.
Typing printable ASCII opens and appends to the query. `space` adds a
space and `backspace` removes the last byte. Each edit highlights the
first enabled match. `up` and `down` wrap, `home` and `end` jump, and
`pageup` and `pagedown` move a page of enabled options without wrapping.
A query with no enabled matches has no active option. Enter keeps it open.

The [pinned Rune headless combobox](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/combobox/mod.rs)
informs the disabled-option behavior and case-insensitive subsequence
ranking. The better score from label and detail wins, with bonuses for
contiguous hits and word boundaries. Ties and blank queries preserve
source order. Leading and trailing spaces are ignored.

The [Rune multi-select tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/integration/combobox_multi.rs)
guide chip removal, stay-open toggles, empty-query Backspace and listbox
semantics. Clear-all and hiding selected matches are Crude conveniences.
Each key event is discrete. Hosts should suppress auto-repeat for destructive
keys and toggles.

Queries are limited to 32 bytes. Home and End
always navigate results. Outside taps are misses. Applications handle
external focus changes. Long strings are clipped to fit and punctuation
outside Crude's bitmap alphabet shows a fallback glyph. Custom ranking,
Unicode editing and IME composition are outside this subset.
