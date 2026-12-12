# Grapheme editor

The [Oil editor](../src/grapheme.oil) moves and edits by default extended
grapheme cluster using [UAX #29 revision 47](https://www.unicode.org/reports/tr29/tr29-47.html#Grapheme_Cluster_Boundary_Rules)
and Unicode 17.0.0. It uses Crude's [UTF-8 codec](utf8.md) and leaves
the [ASCII editor](editor.md) independent.

## Replay

The [scene](../examples/grapheme.oil) starts with `CAFÉ☕️🇯🇵👩🏽‍💻`.
The E and combining acute accent are two scalars. The final cluster
contains a woman, skin tone, zero-width joiner and laptop. The seven
clusters take 13 scalars and 35 bytes. The initial selection runs from
byte 35 back to byte 20. Numbers under clusters are byte lengths.
Each bar grows up to 16 bytes.

From the repository root, with the [locked compiler](../README.md#build), build the
[standalone driver](../examples/grapheme_main.oil) to a new path.

```bash
mkdir -p out
./oil build src/surface.oil src/utf8.oil src/grapheme_data.oil src/grapheme.oil \
    src/text.oil src/png.oil src/ui.oil src/widgets.oil \
    examples/grapheme.oil examples/grapheme_main.oil -o out/grapheme
read -ra replay < tests/grapheme.replay
out/grapheme tree "${replay[@]}"
out/grapheme png "${replay[@]}" > out/grapheme.png
out/grapheme tree selectall type 'áक्ष🇯🇵' shift+left
out/grapheme tree trim
```

The [replay](../tests/grapheme.replay) taps before the last cluster,
selects the flag backwards, deletes it, inserts a coffee and selects the
new cluster at bytes 12–18. `trim` on the original sample keeps 12 bytes.
A cut at byte 16 would divide the flag.

- Tap the field to move to the nearer insertion point. The viewport shows
  up to seven clusters. Left and Right move one cluster or collapse a
  selection to its corresponding edge. Home and End jump to either end.
  Add `shift+` to move only the caret. Use `ctrl+a` or `selectall` to select all.
- `backspace` and `delete` remove the selection or the preceding or following
  cluster. A single UTF-8 scalar or `space` replaces the selection. The four
  illustrated buttons insert complete clusters. `reset` restores the sample.
- Standalone `type TEXT` replaces the selection in one operation. The
  scene exposes `grapheme_scene_text(value, allowed)` for that operation
  and `grapheme_scene_key(key, allowed)` for commands and individual scalars.
  Oil strings and command-line arguments cannot contain NUL. The cell
  API below supports NUL. The tree includes the exact text, sorted selection,
  directional endpoints and all byte boundaries.
- The scene uses cells 41000–41261 for a 128-byte editor and 41264–41391
  for incoming strings, within the gallery's 41000–48999 reservation.
  It allocates no byte snapshots. A gallery build needs `utf8` before
  `grapheme` and the generated `src/grapheme_data.oil` before the editor.

## Cell API

Compile `src/surface.oil`, `src/utf8.oil`, `src/grapheme_data.oil` and
`src/grapheme.oil` in that order. Byte spans use one cell per byte.
Offsets are relative, zero-based and include the exclusive end.

- `grapheme_boundaries(base, size, dest)` segments an existing span.
  Reserve a disjoint `size + 1` cells at `dest`. On `ok(n)` read entries
  0 through n, starting at zero and ending at size. An empty span writes
  one zero. Invalid input leaves the destination untouched.
- For editing, reserve `grapheme_cells(capacity)` cells at a caller-chosen
  base `b` and call `grapheme_init(b, capacity)` for an empty editor.
  The allocation takes `6 + 2 * capacity` cells including a five-cell
  header, the UTF-8 bytes and the boundary map. Give each editor exclusive
  storage and leave the header, bytes and map under its control.
- Read the current UTF-8 span with `grapheme_bytes(b)` and
  `grapheme_length(b)`. `grapheme_offset(b, i)` accepts cluster indices
  from 0 through `grapheme_count(b)`. `grapheme_anchor(b)` and
  `grapheme_caret(b)` return byte positions. The corresponding
  `grapheme_anchor_index` and `grapheme_caret_index` return cluster indices.
- `grapheme_is_boundary(b, byte)` tests membership.
  `grapheme_floor(b, byte)` and `grapheme_ceil(b, byte)` round out of a
  cluster and clamp beyond the end. `grapheme_previous(b, byte)` and
  `grapheme_next(b, byte)` require exact boundaries and stop at the ends.
- `grapheme_select(b, anchor, caret, allowed)` rejects either endpoint inside
  a cluster or outside the text. Pass the same byte twice to place a caret.
  `grapheme_key(b, key, allowed)` handles the navigation, selection and
  deletion commands above. Use `grapheme_replace(b, source, size, allowed)`
  to insert or replace text from a disjoint UTF-8 cell span. A splice can
  join its neighbors or re-pair regional indicators. The editor rebuilds
  the map and collapses both endpoints at the first boundary at or after
  the inserted bytes, including after a deletion.
- `grapheme_truncate(b, byteBudget, allowed)` retains the longest complete
  prefix that fits and clamps each endpoint independently. To limit by
  cluster count, use the corresponding `grapheme_offset` as the budget.
  To obtain just the prefix length, use `grapheme_floor`.

Successful selection, movement, deletion and replacement return
`ok(caretByte)`. Truncation returns `ok(retainedBytes)`. Errors are 1 for a
denied action, 2 for malformed UTF-8 or invalid boundary (also a missed
scene tap), and 3 for invalid storage, overlap, capacity or unknown command.
Failed edits preserve the text, map and selection. The model has no global
scratch or heap. Segmentation and replacement are linear in the bytes
scanned. Keyboard movement uses stored indices. Byte lookup uses binary
search with at most 21 comparisons in the current Oil workspace.

## Evidence and limits

Run `OIL="$PWD/oil" tests/grapheme.sh`. On x64, set
`QEMU_AARCH64` to the ARM64 emulator to run the same tests on both
targets and compare trees, RGB and PNG before and after replay.
No network, Python or external Unicode library is needed for this suite.

The [conformance test](../tests/grapheme_conformance.oil) runs all **766**
[Unicode 17.0.0 cases](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt)
with no skips. The 1,990 input scalars have 2,157 break markers including
both ends and 599 non-break markers. It checks every offset map, movement
in both directions, Shift selection, backspace, and rounding and truncation
at every byte. The suite also compares the property stream for all
1,114,112 code point positions, including unassigned and surrogate
positions, with the SHA-256 derived from the source tables. UTF-8 input
still rejects surrogate code points. These fixtures sample sequences.
They do not exhaust all possible strings.

[Edit tests](../tests/grapheme.oil) exercise failures, long combining runs,
joins after edits and two cases from Rune at d14c951. They check the
[reversed selection](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/tests.rs#L380-L399)
using already normalized LF input, and [insertion and deletion beside Japanese text](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/tests.rs#L676-L718).
They cover text and endpoints. History, rich marks, paste conversion,
word movement, IME and clipboard input are outside this model.

Default segmentation has no script exclusions or language tailoring.
It follows the Unicode Indic Conjunct Break properties. For example,
Devanagari `क्ष` forms one cluster while Tamil `க்ஷ` has boundaries
at bytes 0, 6 and 9. Language-specific syllable editing may require other
stops. Movement follows logical text order. The editor preserves input
bytes without normalization. The scene draws Crude's limited ASCII font
and four exact illustrated samples. Other clusters show the first code
point in hex. There is no general glyph rendering for Arabic, Indic
scripts, CJK or other non-ASCII scripts, no shaping and no bidi layout.

## Unicode data and license

The [property lookup](../src/grapheme_data.oil) and [test rows](../tests/grapheme_breaks.txt)
derive from Unicode 17.0.0 data © 2025 Unicode, Inc., distributed under the
[Unicode License v3](grapheme-LICENSE.txt). Keep this notice and license
with the data or accompanying documentation. The lookup combines
[Grapheme_Cluster_Break](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakProperty.txt),
[Indic_Conjunct_Break](https://www.unicode.org/Public/17.0.0/ucd/DerivedCoreProperties.txt)
and [Extended_Pictographic](https://www.unicode.org/Public/17.0.0/ucd/emoji/emoji-data.txt).
The test rows retain every marker and scalar in order, removing comments,
blank lines and surrounding whitespace.

For an independent audit, download those three files and
`GraphemeBreakTest.txt` from the links above into one directory using their
original basenames. Run `python3 tests/grapheme_unicode.py DIRECTORY`.
The [audit script](../tests/grapheme_unicode.py) verifies four pinned
SHA-256 sums, derives the property hash and compares both checked-in
outputs byte for byte. Add `--write` to regenerate them.
