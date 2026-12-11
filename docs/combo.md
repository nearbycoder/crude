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

## Using the control

- After `surface`, call `combo_init(base, capacity, x, y, width, rows)`.
  Reserve `combo_cells(capacity)` disjoint cells within 41000–48999.
  `combo_valid(base, capacity)` checks this range for 1–124 options.
  Width must be at least 224 pixels. Allow 46 pixels for the trigger,
  an 8-pixel gap, 40 pixels per visible row and 3 pixels below the list.
- While closed, append options with
  `combo_add(base, label, detail, enabled, chosen)`. It returns false
  without appending on invalid input, including a second initial choice
  or a disabled initial choice. Labels take 1–32 printable ASCII bytes,
  details 0–24. The insertion index is the stable option ID.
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

## Interaction and scope

`press` or `enter` opens on the current choice, then commits the active
option. Tapping the field toggles the list. `escape` cancels filtering.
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

This implementation is single-select with a 32-byte query. Home and End
always navigate results. Outside taps are misses. Applications handle
external focus changes. Long strings are clipped to fit and punctuation
outside Crude's bitmap alphabet shows a fallback glyph. Multi-select chips,
custom ranking, Unicode editing and IME composition are outside this subset.
