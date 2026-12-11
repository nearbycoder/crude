# Keyed forms

[Team settings](../examples/forms.oil) edits a team name, seat count and
invitation switch. Save validates all fields and checks name availability
after 400 ms on the gallery clock. The example reserves **Orbit** in any
ASCII casing. It simulates delayed responses locally. No server is needed.

## Try it

With `forms` registered in the [gallery](gallery.md), run these commands
from the repository root. Use a fresh output path for the build.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery tree forms ctrl+a delete tab ctrl+a 0 enter
out/gallery a11y forms ctrl+a O r b i t enter at 400
out/gallery --scene forms --script examples/forms.json --at 0.5 --tree -
out/gallery --scene forms --script examples/forms.json --at 0.76 --snap out/forms.png
```

The first command after the build shows both errors and returns focus to
the empty name. The next shows the reserved name error. In the [timed
script](../examples/forms.json), Save starts a check for Orbit at 100 ms
and another for Sky at 360 ms. At 500 ms the old rejection arrives while
Sky is pending. At 760 ms Sky, seven seats and link invitations commit
together. Use an explicit `--at` to advance past the final input event.

- Tab and Shift+Tab (`back`) cycle through the six controls. Tap an editor to
  place its caret. Use Ctrl+A, Left, Right, Home, End, Delete and Backspace.
  Headless `space` inserts a space. The name accepts drafts up to 19 bytes
  and validates 3–18. Seats accepts five draft bytes and validates 1–24.
- Use the seat buttons or Up and Down to step by one. Page Up and Page Down
  step by five. Steps stop at the limits. A step on an invalid draft sets
  it to one.
- Enter or `press` in an editor submits. On the switch or buttons it activates
  that control. Ctrl+S submits from anywhere. Escape or Cancel restores
  the last saved values. Reset loads the defaults for review. Save applies
  them and Cancel undoes the reset.

## Use the model

Build [surface.oil](../src/surface.oil) before [forms.oil](../src/forms.oil)
for the arithmetic and cell helpers. The model needs no active surface.
Each instance owns **6 + 264 × capacity** consecutive cells. Call
`forms_cells(capacity)` to validate the size and choose a disjoint base.
The gallery example uses 41000–41797 for three fields and 41800–41809
for its clock, selection, save count and two queued responses. It also
uses six standard Crude column nodes. Painting, typing and stepping
consume no immutable byte snapshots in the form code.

```oil
forms_init(base, 3, epoch);
forms_text(base, "team", "Cedar", 3, 18);
forms_integer(base, "seats", "6", 1, 24);
forms_checkbox(base, "invite", false, false);
forms_async(base, "team")
```

Register fields in focus order before the first submit. Keys compare
exactly and must be unique, nonempty printable ASCII up to 63 bytes.
The model accepts up to 63 printable ASCII bytes per draft. The initial
value sets both the default and the initial cancel target. It can be
incomplete, for example an empty required name. Validation runs on the
first blur, changed input and submit.

| Field | Validation | Editing |
| --- | --- | --- |
| `forms_text(base, key, initial, min, max)` | Inclusive byte length within 0–63. A positive minimum rejects all-space text. | `forms_edit` replaces a draft. `forms_replace` edits a byte range. |
| `forms_integer(base, key, initial, min, max)` | Decimal digits in an inclusive unsigned 32-bit range. Leading zeros are allowed. | Edit the raw draft as text, or call `forms_set_number` with an in-range integer to write canonical digits. |
| `forms_checkbox(base, key, initial, required)` | Both arguments are booleans. A required box must be checked. | `forms_check` sets a boolean. |

Pass `(base, key, value, allowed)` to the setters. For `forms_replace`,
insert `start, end` before `value` to replace the half-open interval.
Changing a draft retires the entire submission and clears remote errors.
Reapplying identical bytes leaves the current check intact.

- `forms_index(base, key)` returns a one-based index or zero for a miss.
  `forms_focus(base, key, allowed)` focuses a field. Pass an empty key
  to move to an external action. `forms_focused(base)` and
  `forms_first_error(base)` return one-based indices or zero for none.
  Get a known index's key with `forms_key(base, index)`.
- `forms_value`, `forms_number` and `forms_checked` take `(base, key, saved)`.
  Pass false for the draft or true for the committed value. The number
  reader returns an Oil result with a parsed integer or a validation code.
  `forms_key` and `forms_value` allocate immutable snapshots. For rendering
  use `forms_data(base, key, saved)` as a read-only address. The first cell
  holds length, followed by the bytes.
- `forms_dirty(base)` compares drafts with committed bytes. Read individual
  fields with `forms_field_dirty`, `forms_touched` and `forms_error`, each
  taking `(base, key)`. Error codes are 0 clear, 1 required, 2 too short,
  3 too long, 4 malformed integer, 5 outside range, 6 unchecked and
  100–4294967295 for application-defined validation failures.

## Submission and delayed answers

1. Give `forms_init(base, capacity, epoch)` a fresh epoch from 1 through
   2147483647 whenever callbacks could survive a rebuild. Use distinct
   epochs for forms sharing a response channel. A ticket combines the epoch
   with a 32-bit submission counter. The counter stops before it can wrap.
2. Call `forms_submit(base, allowed)`. A handled invalid submission returns
   `ok(0)`, exposes every local error and focuses the first in registration
   order. A valid submission returns `ok(ticket)` with a nonzero generation.
   Even submitting the same values again replaces the previous ticket.
3. For each field configured with `forms_async(base, key)`, capture its
   draft and ticket. The caller runs the check. Inspect `forms_waiting(base,
   key)`, `forms_pending(base)` and `forms_generation(base)` as needed.
   Pass the captured ticket to `forms_resolve(base, ticket, key, error,
   allowed)` exactly once per field. Zero accepts the value. On failure,
   focus goes to the earliest failing field even if answers arrive in
   reverse order. The example maps code 100 to “Name is taken”.
4. Call `forms_commit(base, ticket, allowed)` once all checks pass, or
   immediately after a valid synchronous submit. It copies every draft to
   committed storage and retires the ticket. `forms_cancel(base, allowed)`
   and `forms_reset(base, allowed)` also retire it and clear validation.
   Both move focus to the first field and preserve committed values.

Edit, focus and resolve return the field index on success. Commit, cancel
and reset return the field count. Rejected operations preserve state.
Their result errors are 1 denied, 2 missing field or empty submission,
3 wrong kind or blocked commit, 4 malformed action payload, 5 stale or
duplicate answer or commit, and 6 exhausted counter. These action errors
are separate from field validation codes. Invalid construction, unknown
getter targets and wrong getter types stop with status 2.

## Rune comparisons and limits

The checks compare Crude behavior against pinned Rune source and fixtures.
They execute Crude on Linux. They do not run Rune or a native accessibility
adapter.

| Reference | Observable checks |
| --- | --- |
| [Rune Field transitions](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit-core/src/controls/field_tests.rs#L217-L297) and [field inspection fixture](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-kit/tests/a11y/golden/fields.json#L73-L108) | Help belongs to the group. During an error the input gains an invalid state and description, and a sibling label has `live-assertive`. Clearing the error restores help. Error color changes without moving the editor. Crude uses fixed single-line messages and its limited pixel font. |
| [Rune number drafts and steppers](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/number_field/tests.rs#L30-L62) and [keyboard and range cases](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-headless/src/number_field/tests.rs#L166-L199) | An invalid numeric draft preserves the saved number. The spin button exposes a four-part range and steps 5 → 6 → 11 → 6 → 5. Rune clamps an out-of-range number on commit. Crude blocks the whole form until corrected. Decimal input and scrubbing are outside this example. |

The multi-field transaction, first-error policy and generation protocol
are Crude API choices. The local directory and two-response queue in the
example stand in for an application service. The model can track one
outstanding answer per configured field.

## Verification

Run [tests/forms.sh](../tests/forms.sh) with Bash and Python 3. It runs
[Oil model and scene tests](../tests/forms.oil) and [gallery assertions](../tests/forms.py),
including the [reserved-name replay](../tests/forms.replay). Before gallery
registration it generates a temporary two-scene registry. Once registered
it uses the regular gallery build. On x64, set the emulator path for
cross-target comparisons. Set `OIL_ARM64` to compare both compilers' ARM64
test executables as well.

```sh
OIL=../oil/bootstrap/seeds/oil-linux-x64 \
OIL_ARM64=../oil/bootstrap/seeds/oil-linux-arm64 \
QEMU_AARCH64=/usr/bin/qemu-aarch64 tests/forms.sh
```
