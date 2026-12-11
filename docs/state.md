# Keyed column state

The [Mixer](../examples/state.oil) rebuilds all three sliders whenever the
order changes. Tap a row to set its level, or use Tab and Back to focus a
track and Left and Right to adjust it. Up and Down swap the focused track
with its neighbor, wrapping at the ends. Press or tap Rotate to move the
first track to the bottom. The [replay](../tests/state.replay) sets Bass to
90, moves it to the top and raises it to 95.

## Retaining controls

1. Give controls unique names with `control_key(index, key)`. For dynamic
   input, [state_key](../src/state.oil) returns the index on success,
   error 2 for a missing index and error 3 for a duplicate or invalid name.
2. Before calling `column` again, call `state_save(base, size)`. Reserve
   `state_cells(count)` cells (3 + 69 per old node) in 41000–48999. Count
   both handles of a range. Keep this storage private until restoration.
3. Build the new column, including keys, slider limits and disabled flags.
   Call `state_restore(base, size)` for switches and sliders. Use
   `state_restore_list(base, size)` for a single-selection list so selection
   remains independent of focus.

Save returns the old node count. Restore returns the number of matching
controls. Error 3 indicates insufficient or invalid storage, an active drag,
or an attempt to restore list selection into a column containing sliders.
Finish or cancel a drag before saving. Check each result before proceeding.

Exact keys and matching control kinds carry values and mixed state. New,
unnamed and changed-kind controls keep their defaults. Missing or disabled
focus targets leave the rebuilt focus in place. Disabled controls keep their
values and reject input. With a missing list selection the new default wins.
Saving again replaces the snapshot, dropping removed keys.

Slider values clamp to the new limits. A changed minimum or step also snaps
to the new grid, with ties rounded up. When both handles return, the lower
one takes priority subject to the new gap. A lone returning handle respects
its partner's default.

[Rune's path rules](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/runtime/commit/path.rs)
use keys along an ancestor path and positional identities for unkeyed
children. Crude compares explicit keys within one column. It has no nested
identity scopes or automatic view lifecycle. See the
[regression tests](../tests/state.oil) for rebuild and input cases.
