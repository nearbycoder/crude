# Film stock select

The [example](../examples/select.oil) starts on Ember. Open the trigger and
type `m i` to highlight Midnight. The checkmark and trigger keep the
committed choice. Enter commits the highlight and changes the landscape.
Escape or a tap outside dismisses it and restores trigger focus.

```sh
tools/build-gallery.sh out/gallery
out/gallery tree select down down
out/gallery png select tap 88 72 m at 1000 i enter > out/midnight.png
out/gallery tree select enter m at 1001 i enter
```

The last command chooses Moonrise. More than 1,000 ms elapsed since
`m`, and no label starts with `i`. At exactly 1,000 ms the prefix is
still `mi`. Search is case-insensitive and leaves the full list in place.
Repeated letters cycle from the next enabled option. Try `enter s s`
to skip disabled Solar and advance through Solstice to Sea Mist.
A mixed prefix searches from the beginning. A miss keeps the highlight
and retains the prefix until timeout, positional navigation or dismissal.
Space activates the control. Typing while closed has no effect.

## Interaction

- Enter, Space, `press`, Up, Down and `alt+down` open on the committed
  option, falling back to the first enabled option.
- In the popup, Up and Down wrap, Home and End jump to the enabled
  edges, and Tab and `back` keep focus in place. Page Up and Page Down
  move to the farthest enabled option within a viewport of the current
  row, or at least one enabled step if available. Pages stop at the ends.
- Enter, Space, `press` or a tap on an enabled option commits and closes.
  Tapping the open trigger dismisses it. Headings never take focus.
  Empty and all-disabled lists can open and dismiss without a choice.

## Popup scrolling

Run each sequence from the initial scene. The committed stock stays Ember.

```sh
out/gallery tree select enter grab 465 150 move 10 197 release 10 350
out/gallery tree select enter wheel 150 160 0 -7.75 wheel 465 180 0 -7.75
out/gallery tree select enter move 200 216
out/gallery tree select enter tap 465 300
out/gallery tree select enter down grab 465 150 move 1 360 escape
```

1. Dragging keeps the original grab point. Releasing outside the popup
   at the bottom leaves `firstRow` at 6 and Moonrise focused.
2. The wheel accumulates fractional pixels over the popup and its rail.
   Two negative 7.75 px samples reach half a 31 px row, rounding to row 1.
   Positive motion reverses scrolling. Both ends clamp without wrapping.
3. Solstice gets a muted highlight and `hovered` in the tree. Enter still
   chooses the bright keyboard focus. Moving onto a heading, disabled
   option or rail, leaving, navigating or scrolling clears the hover.
4. A track tap now scrolls 90% of the viewport rounded to whole rows,
   reaching row 6 here. Tap above the thumb to return. On longer lists a
   held press repeats after 300 ms and every 60 ms until the thumb catches
   the pointer or reaches the end.
5. Escape during capture restores row 0 and focus on Solstice. Another
   Escape dismisses the popup and focuses the trigger. Scrolling keeps
   the active option while visible, then finds the nearest enabled option.
   If none is visible the listbox takes focus and arrows resume navigation.

## Embedding the control

Use [select.oil](../src/select.oil) with the usual gallery base sources.
The caller owns all storage. There is no separate scratch buffer.

1. After creating the surface, reserve `select_cells(capacity)` disjoint
   cells in 41000–48999. Use `select_valid(base, capacity)` to check the
   block. Capacity is 1–83 options. Call
   `select_init(base, capacity, x, y, width, rows)` with width at least
   176 and a page of 1–63 physical rows. Allow 44 px for the trigger and
   `14 + 31 * rows` px below or above. The popup matches the trigger
   width, prefers the space below and flips above when needed.
2. While closed, append each option with
   `select_add(base, id, label, group, detail, enabled, chosen)`.
   Use printable ASCII. IDs are unique, nonblank and at most 16 bytes.
   Labels may repeat and take 1–32 bytes with at least one non-space.
   Group and detail take up to 20 bytes each. Blank fields are absent.
   A new nonblank group adds a heading before its first option. Invalid
   additions, including a second choice or a disabled choice, return false
   without appending.
3. Route `select_key(base, key, allowed)` and
   `select_tap(base, x, y, allowed)`. Feed nondecreasing absolute
   milliseconds to `select_tick(base, ms)` before events. It returns true
   when the displayed prefix expires or a held track scrolls. `select_expand(base, allowed)`
   opens idempotently. `select_choose(base, index, allowed)` commits an
   enabled option in the open list even if scrolled offscreen.
   `select_close(base)` cancels. `select_disable(base, true)` also closes.
4. Call `select_step_closed(base, true)` to opt into closed Up and Down
   stepping. These keys commit without opening and clamp at enabled ends.
   With no choice, Down selects the first enabled option and Up the last.
   Alt+Down still opens. Initialize again to reset the entire block.
5. Paint with `select_paint(base)` or split `select_paint_trigger(base)`
   and `select_paint_overlay(base)` across layers on the same surface.
   `select_tree(base, key, name)` emits one JSON line. Supply nonblank
   printable ASCII of up to 32 and 80 bytes respectively. The trigger
   controls a keyed listbox whose active descendant references a keyed
   option. All options retain full labels, positions and group metadata.
   Only visible options have bounds. The tree uses Crude role names.

Offer presses to `select_pointer(base, phase, x, y, allowed)` first. On
`down`, error 2 allows an ordinary tap. After capture send `move` and
`up` even outside, or `cancel` on capture loss. `select_captured(base)`
includes thumb and track holds. For permitted, uncaptured motion call
`select_hover(base, x, y, inside)` and repaint on true. `select_hovered(base)`
returns an option index or 512. Pass vertical motion to
`select_wheel(base, x, y, dy, allowed)` in millionths of a pixel biased
by 1,000,000,000,000. The listbox reports scrollbar bounds, thumb
geometry, capture state and row range when overflowing.

Events return an active or committed zero-based insertion index or 512
for none. Denied input, a disabled control or a disabled option yields
error 1. A miss or invalid choice yields 2. Unsupported keys, invalid
phases and competing input during capture yield 3. Errors preserve state.
Use `select_find(base, id)` for ID lookup,
`select_selected`, `select_active`, `select_open` and
`select_trigger_focused` for state. `select_count` counts options.
`select_rows`, `select_first` and `select_visible` use physical rows,
including headings. These getters take the base.

## Reference and limits

The [tests](../tests/select.oil) follow the disabled Banana, modal Tab,
dismissal, choice and closed stepping cases in Rune's
[headless select tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/select_tests.rs).
Navigation follows the [runtime focus group](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/input/focus/keys.rs)
used by Select. An isolated comparison with that revision's Rust helpers
matched 448 closed stepping cases (32 disabled masks, seven current
values, both directions) and 200 ASCII prefix events on the film options.
This checks those decisions only. The full Rune runtime and its rendering
were outside the comparison.

The [Rune track and drag handlers](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/scroll_bar/press.rs)
inform the grab and held paging behavior. Crude displays whole rows and
omits quarter-row steering, platform jump preferences and fading rails.
Crude uses a fixed-height single-select popup, a local focus model and
a bitmap font. Long fields clip visually and unsupported punctuation
uses the fallback glyph. The example shows the first 13 prefix bytes.
Matching keeps 32 bytes and tracks whether longer input can still cycle.
There is no Unicode folding, IME, custom row renderer,
external focus manager or native accessibility bridge.
