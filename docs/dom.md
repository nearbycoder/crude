# Browser controls

[Trailbook](../examples/trail/) is a standalone responsive form. The
[Oil model](../examples/trail/trail.oil) registers the controls, validates
edits, handles reset and decides when to disable the notes. The
[browser adapter](../src/dom.mjs) mounts native HTML controls, so the
platform handles focus, typing, selection, clipboard shortcuts and touch.
It leaves the [canvas gallery](pages.md) unchanged.

## Try it

Run from the Crude root with the [macOS or Linux build prerequisites](../README.md#build).
The builder uses a checked snapshot of the compiler in `oil.lock` by default.
Pick a fresh output path. Python here only serves static files.

```sh
mkdir -p out
tools/build-controls.sh out/trail
python3 -m http.server 8000 --bind 127.0.0.1 --directory out/trail
```

Open [Trailbook](http://127.0.0.1:8000/) and edit the name. Use Tab and
Shift+Tab to change controls, arrows to pick an activity or adjust distance,
and Space to toggle a checkbox or switch. Turning off notes leaves the
draft intact. The preview stacks above the form on narrow screens. **Copy
summary** writes plain text to the clipboard. If the browser refuses, the
demo selects the preview for manual copying. Reset starts a new generation.
Nothing is saved across reloads.

## Build your own form

Supply `dom_setup` and `dom_changed` in an Oil source file. For example,
save the following in `out/invite.oil`.

```oil
fn dom_setup(base: u64, generation: u64) -> unit needs { native } {
    semantics_init(base, 2, generation);
    semantics_control(base, 1, "include", "switch", "Include a message", 1, false);
    dom_text(base, 2, "message", "Message", 12000, 512, "", true, false)
}

fn dom_changed(base: u64, id: u64, action: bytes) -> unit needs { native } {
    if id == 1 && equal(action, "click") {
        semantics_disabled(base, 2, semantics_value(base, 1) == 0)
    }
}
```

Run `tools/build-controls.sh out/invite out/invite.oil`. Additional Oil
files can follow in dependency order. The builder places `controls.wasm`,
`dom.mjs` and `dom.css` in the new directory. Save this as
`out/invite/index.html` and serve that directory as above.

```html
<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Invitation</title>
<link rel="stylesheet" href="./dom.css">
<form aria-label="Invitation"></form>
<script type="module">
  import {controls, mountControls} from "./dom.mjs"
  const response = await fetch("./controls.wasm")
  const model = controls(await WebAssembly.compile(await response.arrayBuffer()))
  const view = mountControls(document.querySelector("form"), model)
</script>
</html>
```

## Model and view contract

- Use [Crude semantics](semantics.md) to register labels, buttons, switches,
  checkboxes, options and sliders. Keep the single group of options together
  in registration order. They render as one radio group. Each mounted form
  needs a stable list of IDs, keys, roles and field types. Labels, values,
  enabled states and ranges may change. Use a fresh nonzero generation
  whenever you reset the group to expire stale requests.
- `dom_text(base, id, key, name, at, capacity, initial, multiline, disabled)`
  adds an input or textarea. Reserve `capacity + 1` cells at `at`, disjoint
  from the group and every other field. The first cell holds byte length,
  followed by UTF-8 bytes. Read the address with `semantics_value(base, id)`.
  The [Wasm host](../src/dom_host.oil) starts the group at 8192, reserves
  cells 60–69 and stages incoming edits at 2048–6143. Place the text after
  the group, starting at or beyond `8192 + semantics_words(capacityOfGroup)`.
- Capacity is 1–4096 UTF-8 bytes per field. A complete replacement must fit,
  be valid UTF-8 and contain no bytes below 32 except LF and Tab in multiline
  fields. Invalid edits restore the prior value. Browser selection and
  intermediate composition stay in the DOM. The model receives the completed
  draft. Editing uses no Oil byte snapshots.
- The host calls `dom_changed` after accepted requests. Handle button clicks
  and dependent fields here. Use `dom_dump(base)` and
  `dom_dispatch(base, generation, id, action, value, source, allowed)`
  for native inspection and replay. `edit` takes a byte length and separate
  source cells. Numeric actions use `value` and ignore `source`. A successful
  dispatch returns the ID. Rejections use the [semantics codes](semantics.md),
  with 4 for malformed or oversized drafts.
- `controls(module)` exposes `tree()` and
  `send(generation, id, action, value, allowed)`. Pass an edit string,
  slider number or zero. The optional `allowed` defaults to true. The result
  is zero on success or the rejection code. This local switch controls
  replay behavior. Enforce access to remote data on the server.
- The optional third argument to `mountControls` accepts `optionLabel`
  and `onChange(tree, event)`. The callback runs once on mount and after
  accepted edits, clicks and slider input. Use `event.key` for application
  effects, `view.announce(text)` for status and `view.destroy()` to remove
  listeners and controls. See the [live preview](../examples/trail/trail.mjs).
  Override `--crude-accent` and `--crude-border` on the form to change colors.

## Verification

Run [`tests/dom.sh`](../tests/dom.sh) with Node.js. It compares native
Linux and Wasm trees and checks rejected actions. On x64, set
`QEMU_AARCH64` to exercise Linux ARM64. Set `PLAYWRIGHT_MODULE` to the
Playwright ES module or `CHROMIUM` to a Chromium executable with Playwright
installed to add the [browser tests](../tests/dom-browser.mjs). These use
a local intercepted origin and check keyboard traversal, names and roles,
Unicode editing, clipboard, touch and reflow. Real mobile keyboards,
screen readers and OS accessibility bridges outside the browser need
separate testing.
