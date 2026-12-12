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
| Choose the old or new side in split view | Left or Right |
| Move to the first line of the previous or next hunk | `[` or `]` |
| Toggle a single line | Space, Press or tap its row on the desired side |
| Clear selection | Escape |
| Reveal two hidden lines | Tap a gap |
| Expand all gaps or reset folds | E or F |
| Collapse or reopen the file | C or tap the filename |

The replay selects the changed departure and the next stop on the new
side, then reveals the folded lines. Plain motion leaves the selection
intact. Navigation skips headings, gaps and expanded context. Switching
layouts preserves both endpoints. Collapsing the file clears the cursor.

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
- `diffview_pick(b, row, side, step, allowed)` toggles a line or expands up
  to `step` lines from the start of a gap. Rows start at 1. Side 0 is old,
  1 is new. A blank split half is a miss.
- Both handlers return `ok(0)` on success, `err(1)` for denied input,
  `err(2)` for a missing target or `err(3)` for an unsupported key.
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

The following read-only records use consecutive cells in field order.
All IDs and indices start at 1, with 0 for absent values.

| Address | Fields |
|---|---|
| `b` | Old and new line counts, edit count, additions, deletions, hunks, visible rows, split flag, cursor point, preferred side, anchor point, focus point, collapsed flag |
| `diffview_row(b, row)` | Kind (1 hunk heading, 2 gap, 3 expanded context, 4 navigable line), first edit index, hidden line count |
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
Rune Kit's [selection](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/diff/state/selection.rs)
uses the starting side for copy. This model uses unified document order
for mixed-side selections.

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
- The fixed timetable painter uses Crude's ASCII font. Patch parsing,
  editing, pointer drag selection, clipboard integration and comments
  are outside this example.

[Oil tests](../tests/diffview.oil) cover model behavior and rendered replay.
The optional [comparison](../tests/diffview-compare.py) compiles five
unmodified Rust modules from a local Rune checkout with Rust 2024 support.
With `OIL` set to the compiler, run
`python3 tests/diffview-compare.py /path/to/rune` at Rune revision
`d14c95174d9eaa414724c7c3fc16035a522790fd`. The 7,200 seeded cases check
hunk boundaries, old and new line numbers, changed byte spans, pairing
distances and missing-LF flags. They do not compare pixels or interactions.
