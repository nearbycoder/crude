# Daybook

[Open Daybook](https://nearbycoder.github.io/crude/daybook/) in your browser.

Daybook is a local notebook for project notes, tasks and decisions.
The Oil program runs as WebAssembly. It searches and orders entries,
builds the reader and editor views, validates drafts and backups, and
owns the undo history. Crude's [DOM bridge](../../docs/dom.md) gives the
editor native HTML inputs with browser selection, composition and undo.

## Build and open

Use the [macOS or Linux checkout setup](../../README.md#build) with Oil beside
Crude, plus Python 3 for the offline packer. From the Crude root, choose a
new directory.

```sh
mkdir -p out
tools/build-daybook.sh out/daybook
```

Open `out/daybook/index.html` directly in a browser with JavaScript and
WebAssembly enabled. This one file includes the compiled model, bridge,
stylesheet and illustrations. Copy it to another computer to bring the
app with you. **Export** your entries separately to bring the data along.
The page makes no network requests.

For a consistent storage origin across builds, serve the directory on a
fixed local host and port.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory out/daybook
```

Open [the local notebook](http://127.0.0.1:8000/). By default the
[builder](../../tools/build-daybook.sh) extracts the compiler recorded
in [oil.lock](../../oil.lock) and verifies the seed hashes. For a local
compiler change, set `OIL_HOME` to the Oil checkout. The native seed
checks the sources and builds the Wasm generator with `--checked`.
The generator takes `--runtime --locations`. The only Wasm import is
`oil.emit_byte`.

## Use the notebook

- On a first visit, open an example or choose **Clear examples** for
  an empty book. On phones, **Browse notebook** opens the library.
- Choose **New entry**. Enter a title, choose or type a project and
  select **Note**, **Task** or **Decision**. A project is optional.
  Create a task from **Open tasks** or prefill a project by starting in
  that project. A new entry from **Pinned** starts pinned.
- In Notes, start a line with `## ` for a heading or `- ` for a list
  item. The reader renders plain text and these two prefixes. HTML and
  links stay literal. Choose **Create entry** or **Save changes** to
  commit. **Cancel** discards the current draft.
- Search looks in titles, projects and notes in the current view. ASCII
  letters ignore case. Other UTF-8 bytes match exactly. The sort button
  switches between the most recently edited entries and title order.
  A separate view lists unfinished tasks. Project names are case-sensitive.
- Pin an entry, complete or reopen a task, or archive an entry. Restore
  an archived entry to edit it again. **Delete entry** is available only
  in Archive. **Undo** reverses the last change, including deletion and
  import. **Redo** reapplies it. A new change or reload ends that history.

| Keyboard | Action |
| --- | --- |
| `/` or Ctrl/Command + K outside a text field | Focus search |
| Down in search, then Up/Down or Home/End | Move between entries |
| Enter on an entry or in search | Open the focused entry or first result |
| Tab, Shift + Tab, Space and arrow keys | Use native buttons, checkboxes and radio groups |
| Ctrl/Command + Enter in the editor | Save a valid draft |
| Escape | Cancel the dialog or return to the list |
| Ctrl/Command + Z, then add Shift for redo | Reverse a notebook change outside a text field |

## Storage and interchange

Committed entries live in `localStorage` under `crude.daybook.v1`.
Browser storage belongs to the origin and profile. Local file storage
can vary by browser and file path. All copies served on the same origin
share one notebook. Keep one writer open. The host checks the previous
value before saving and warns on changes in another tab. This check
cannot serialize simultaneous writes. If storage is unavailable, the
page keeps edits in memory and offers export.

**Export** downloads `daybook.json`. **Import** stages the complete file
for review. Confirming replaces the whole notebook, including archived
entries. A rejected file leaves the current book intact. If saved data
cannot be read, the app protects it until you confirm a valid import.
Use exports for backups. Neither the offline HTML file nor a reload
preserves an uncommitted editor draft.

A minimal one-entry backup looks like this.

```json
{
  "format": "crude.daybook.v1",
  "entries": [
    {
      "type": "Task",
      "updated": "2026-03-28",
      "title": "Check the proofs",
      "project": "Studio",
      "body": "- Check margins\n- Check captions",
      "pinned": true,
      "archived": false,
      "done": false
    }
  ]
}
```

The array holds up to 128 entries, newest first. All fields are required
and keys must be unique. The three type names use the spelling above.
Only a task can have `done` set to true. Dates are calendar dates from
year 0001 through 9999. The browser supplies the local date when saving.
The title must contain a non-space character. Title, project, notes and
search accept 144, 48, 4096 and 96 UTF-8 bytes respectively. ASCII
control bytes below 32 are rejected except for tabs and line feeds in
notes. Files are limited to 1,150,000 UTF-8 bytes. The compact export fits
even with all 128 entries and escaped characters at their limits.

## Adapt the example

Start with the Oil callbacks and keep the browser bindings small.

| Source | Responsibility |
| --- | --- |
| [model.oil](model.oil) | Entry layout, workspace addresses, calendar math and initial examples |
| [index.oil](index.oil) | Views, project counts, ordering and substring search |
| [actions.oil](actions.oil) | Crude control registration, modal states, guarded dispatch, commit and undo |
| [document.oil](document.oil) | JSON schema, strict import checks and portable export |
| [view.oil](view.oil) | Ordered rows, reader lines, labels, disabled states and focus requests |
| [main.oil](main.oil) | One call to the reusable document bridge per host request |
| [daybook.mjs](daybook.mjs) | DOM binding, keyboard events, browser storage, file picker and downloads |
| [index.html](index.html), [daybook.css](daybook.css) and [coast.svg](coast.svg) | Responsive shell, native dialogs, icons and illustration |
| [pack.py](pack.py) | Offline packaging with the Python standard library |

For a custom host, use the separate `daybook.wasm`, `dom.mjs` and
`dom_document.mjs` in the output directory. For example, run the
following from the Crude root with Node.js.

```sh
node --input-type=module <<'JS'
import {readFile} from "node:fs/promises"
import {documentModel} from "./out/daybook/dom_document.mjs"
const module = await WebAssembly.compile(await readFile("out/daybook/daybook.wasm"))
const model = documentModel(module)
const view = model.tree()
const search = view.controls.children.find(c => c.key === "search")
if (model.send(view.controls.generation, search.id, "edit", "June")) throw Error("Search failed")
console.log(model.tree().items.map(item => item.title))
console.log(JSON.parse(model.write()).entries.length)
JS
```

[The document adapter](../../src/dom_document.mjs) layers three
operations on [Crude controls](../../src/dom.mjs). `read(text, {restore:
true})` loads the saved document at startup. `read(text)` validates and
stages an import. Both return zero on success or a numeric error.
`write()` returns compact JSON. Read a fresh `tree()` after each accepted
action. Use the current generation when calling `send`. Row numbers are
valid for that generation only.

The [Oil adapter](../../src/dom_document.oil) reserves control ID zero
for the calendar, transfer and export requests. It stages UTF-8 chunks in
cells 2048–6143, uses cells 60–71 for the protocol and reserves 1,150,000
cells at 3,000,000 for a document. Daybook keeps its control groups and
scratch space below cell 65,536. The committed, previous and incoming
notebooks occupy disjoint banks beginning there. The [Crude JSON
reader](../../src/json.oil) uses separate scratch space after those banks.
Adjust the storage calculations and capacity tests together if you
change the limits.

## Verify

Run `tests/daybook.sh` with Node.js. It compares the [native replay](../../tests/daybook.oil)
with [the generated Wasm module](../../tests/daybook.mjs) after each
event. Set `QEMU_AARCH64` on Linux x64 for the ARM64 comparison.
Set `PLAYWRIGHT_MODULE` to Playwright's absolute ES module path, or
install Playwright locally and set `CHROMIUM` to a browser executable.
With an optional `AXE_CORE` path to a local `axe.min.js`, the
[browser suite](../../tests/daybook-browser.mjs) adds accessibility
audits on desktop and touch layouts.

```sh
tests/daybook.sh
```

The browser tests cover the offline file, a local intercepted origin,
focus, keyboard and touch interaction, 320-pixel reflow, persistent edits,
conflicting tabs and file exchange. Device keyboards, screen readers
and browsers other than Chromium need separate testing.
