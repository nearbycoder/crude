# Ferry timetable diff

The [example](../examples/diffview.oil) compares two timetables at startup.
One departure moves from 08:20 to 08:45, the Jetty stop changes to Dunes
and a new Wharf stop appears. The stronger red and green backgrounds
mark the changed words within each paired line.

```sh
out/gallery tree diffview
out/gallery png diffview tab tap 367 116 shift+down e > ferry.png
```

| Action | Input |
|---|---|
| Switch unified and split layouts | Tab, Back or tap the view name |
| Move the cursor | Up, Down, Home, End, Page Up or Page Down |
| Extend an inclusive selection | Hold Shift with a movement key |
| Select a range with the pointer | Drag from any hunk line in either direction |
| Cancel a drag and restore the previous range | Escape during capture or a pointer cancel event |
| Copy the selection or cursor line | Ctrl+C, `cmd+c` or `copy` |
| Choose the old or new side in split view | Left or Right |
| Move to the first line of the previous or next hunk | `[` or `]` |
| Toggle a single line | Space, Press or tap its row on the desired side |
| Clear selection | Escape |
| Reveal two hidden lines | Tap a gap |
| Expand all gaps or reset folds | E or F |
| Collapse or reopen the file | C or tap the filename |
| Add or toggle a review at the cursor | M |
| Review the selection's focus, falling back to the cursor | `enter` in replay or inspector input |
| Expand or collapse a review | Tap its review row |
| Jump to the next review and open it | N, wrapping at the end |

The replay selects the changed departure and the next stop on the new
side, then reveals the folded lines. Plain motion leaves the selection
intact. Navigation skips headings, gaps and expanded context. Switching
layouts preserves both endpoints. Collapsing the file clears the cursor.

## Drag, copy and review examples

Each command starts a fresh visit. Coordinates are local to the 496 × 368 scene.

```sh
# 36. Drag across both departure times. Escape restores the Home cursor.
out/gallery tree diffview home grab 100 100 move 350 152 escape
# 37. Start on the new side, cross the divider and the fold, finish at Wharf.
out/gallery tree diffview tab grab 367 116 move 100 290 release 100 290 ctrl+c
# 38. Copy three unified lines, then clear the selection. The text remains.
out/gallery tree diffview grab 100 100 move 350 152 release 350 152 ctrl+c escape
# 39. Attach a note to new line 2 and switch to split view.
out/gallery tree diffview tap 100 130 m tab
# 40. Collapse the note, then jump back to it and reopen it.
out/gallery png diffview tap 100 130 m tap 300 150 end n > review.png
```

The first press previews the selection. Releasing on a single line that
was already selected clears it unless the drag reached another line.
Across hunks, headings, gaps, revealed context and review rows leave the
last endpoint in place. Split drags keep the pressed side even across the
divider. For example, `tab grab 100 116 move 367 257 release 367 284`
ends at Jetty because Wharf has no old line. Pressing the empty half
at (100, 284) directly misses.

The tree reports `dragging`, `selection`, `clipboard` and `clipboardBytes`.
The clipboard starts as JSON `null`. Copying an empty line produces
`""` and zero bytes. The footer shows the byte count after copying.
Each review button has bounds, a stable `review` ID and `point`, a label
such as “Expand review 1 on new line 2” and an `expanded` flag. Opening
it exposes the note as a text child. Reviews stay attached through
layout, context and file fold changes. Jumping moves the cursor and
preserves any selection.

## Model

Build [diffview.oil](../src/diffview.oil) after surface and UTF-8. The
gallery example also uses the standard text, widget and slider helpers.

```oil
let b = 41000;
let scratch = 44800;
match diffview_init(b, scratch, "a\nb\nc\n", "a\nB\nc\n", 1) {
    ok(hunks) {
        let first = diffview_key(b, "down", 5, true);
        let extend = diffview_key(b, "shift+down", 5, true);
        let size = diffview_copy(b, scratch);
        ensure(size == 3, "expected a newline b")
    }
    err(code) { let failed = fault("invalid diff", code); }
}
```

Reserve **3,800 cells** at `b` and **4,100 disjoint scratch cells**.
Initialization copies both sources, computes the edit script and projects
unified rows. The final argument is context lines per side of each change.
Use 3 for Rune's default. Initialization returns the hunk count, or
`err(2)` for invalid storage or capacity and `err(3)` for malformed UTF-8.
An error leaves the previous model intact. Scratch can be reused immediately.

- `diffview_key(b, key, page, allowed)` takes the lowercase names above,
  including `shift+down` and `shift+pageup`. Page size counts navigable
  rows, with a minimum of one. The example uses five.
- `diffview_pick(b, row, side, step, allowed)` toggles a line or review or expands up
  to `step` lines from the start of a gap. Rows start at 1. Side 0 is old,
  1 is new. A blank split half is a miss.
- `diffview_pointer(b, phase, row, side, allowed)` accepts `down`, `move`,
  `up` and `cancel`. Pass row zero outside the viewport. A missed down
  returns `err(2)` so the window can try a tap. During capture only
  pointer events and Escape are accepted. `diffview_dragging(b)` reports
  capture. Cancel restores cursor, preferred side and both endpoints.
- Key, pick and pointer handlers return `ok(0)` on success, `err(1)` for
  denied input, `err(2)` for a missing target or `err(3)` for an unsupported
  key or invalid gesture sequence.
- `diffview_rows(b)` excludes the file header. An unchanged or collapsed
  file has zero rows. `diffview_split(b)` reports the layout.
  `diffview_cursor_row(b)` returns zero when there is no cursor.
- `diffview_at(b, row, side)` returns a stable point, falling back to the
  populated half. Zero means no line. A point encodes twice the document
  edit index plus the side. `diffview_id(b, point)` resolves the source ID.
- `diffview_selected(b, point, false)` tests a painted line. Passing
  `true` includes the cursor as a fallback when there is no selection.
  `diffview_copy(b, out)` writes raw UTF-8 to 2,049 disjoint caller cells
  and returns the byte count. It joins hunk lines with LF, skips gaps
  even when expanded and filters to one side in split mode if the
  endpoints share a side. Zero bytes can also mean one empty line.
- `diffview_has_clipboard(b)` distinguishes a copied empty line from an
  untouched clipboard. `diffview_clipboard(b, out)` reads the saved copy
  into 2,049 disjoint cells and returns its exact byte count. The model
  snapshots endpoints and layout against immutable source bytes. Denied
  or targetless copy leaves the previous snapshot intact. The gallery
  uses initialization scratch to cache the bytes for inspection.
- `diffview_annotate(b, point, allowed)` attaches an expanded review to
  a hunk point and returns `ok(id)`. Invalid or duplicate targets and
  exhausted slots return `err(2)`. `diffview_review_at(b, point)` returns
  its ID or zero. The application supplies the note content. A successful
  initialization resets reviews, gestures and the internal clipboard.

The following read-only records use consecutive cells in field order.
All IDs and indices start at 1, with 0 for absent values.

| Address | Fields |
|---|---|
| `b` | Old and new line counts, edit count, additions, deletions, hunks, visible rows, split flag, cursor point, preferred side, anchor point, focus point, collapsed flag, saved copy anchor, focus and split flag |
| `diffview_row(b, row)` | Kind (1 hunk heading, 2 gap, 3 expanded context, 4 navigable line, 5 inline review), edit index, hidden line count or review ID |
| `diffview_review(b, id)` | Point and expanded flag, for IDs 1 through 6 |
| `diffview_edit(b, index)` | Old ID, new ID, partner edit index, hunk number, expansion flag |
| `diffview_line(b, id)` | Text cell address, byte length, missing LF flag, matched new ID for old lines, change start, change end |

New IDs follow all old IDs. Subtract the old line count to get a new
line number. Change offsets form one half-open byte range per side.
Two zeroes mean no highlight. Only pass valid record indices and points
from the current model. Requery rows after changing the layout or folds.

## Reference and limits

The implementation follows Rune's [line diff](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/diff/compute.rs),
[pairing](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/diff/pairs.rs),
[word ranges](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/diff/words.rs)
and [headless selection and copy rules](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/diff/state.rs).
The [gesture machine](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/line_selection.rs)
and [gutter handlers](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/diff/view/actions.rs)
guide capture, cancellation and split-side tracking. Crude uses the
whole row for this gesture and samples the release coordinates too.
Rune Kit's [selection](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/diff/state/selection.rs)
uses the starting side for copy. Crude retains headless document order
for unified and mixed-side selections. The clipboard is local to this
model. There is no OS clipboard, character-level drag or Shift-click.

Rune Kit's [annotations](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/diff/state.rs)
allow several app widgets per line. Crude supports six reviews, one per
side-specific hunk point. The demo supplies fixed timetable comments
and a single row per review, with no composer or persistent storage.
The replay key `enter` uses the selection's focus for a range comment.
Use M in the X11 gallery, where Return is mapped to Press.

- One file, at most 96 lines and 2,048 input bytes **combined**. Inputs
  are NUL-free UTF-8. LF splits lines, CRLF normalizes to LF and a missing
  final LF counts as a change. Line comparison preserves whitespace.
- Bidirectional Myers finds line matches. Context ranges that touch merge.
  The longer change block may shift to improve pairing by more than 0.5
  per pair. Similarity uses fixed point with 12 fractional decimal places.
  Close ties can differ from Rune's floating-point scores.
- Word matching uses a forward Myers search over runs of words, runs of
  spaces and single punctuation or other scalars. Either side exceeding
  1,000 UTF-16 units suppresses both highlights.
- The fixed timetable painter uses Crude's ASCII font. Patch parsing
  and file editing are outside this example.

[Oil tests](../tests/diffview.oil) cover model behavior and rendered replay.
The optional [comparison](../tests/diffview-compare.py) compiles seven
unmodified headless Rust modules from a local Rune checkout with Rust
2024 support. A small event adapter supplies the key and modifier types.
With `OIL` set to the compiler, run
`python3 tests/diffview-compare.py /path/to/rune` at Rune revision
`d14c95174d9eaa414724c7c3fc16035a522790fd`. The 7,200 seeded cases check
hunk boundaries, old and new line numbers, changed byte spans, pairing
distances and missing-LF flags. They also compare Oil drag-and-copy results
with Rune's keyboard copy action for unified, old and new ranges. Supply
`out/gallery` as a second argument to check the example's tree, including
cancel, clipboard contents and review labels. These checks do not compare
Rune pixels or run the Rune window system.
