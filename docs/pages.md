# Browser gallery

[Open the gallery](https://nearbycoder.github.io/crude/). The 77 registered
scenes and three standalone demos run locally as Oil WebAssembly modules.
The page downloads a module when you open its card. Search with **/** or
filter by category. To share a demo, open it and choose **Copy link**.

## Link previews

The gallery, Daybook and each demo have their own 1200 × 630 preview.
A copied link such as [Liquid metal](https://nearbycoder.github.io/crude/demo/material/)
opens the interactive demo and preserves the selected category. Links ending
in `#material` still open the demo, but preview services only receive the
part before `#` and show the gallery card.

The [Oil painter](../site/social.oil) renders each demo card from its
opening frame. The Pages build adds Open Graph and large Twitter Card tags
to the static HTML and versions each PNG by content. Preview services can
cache the previous HTML until they fetch the page again.

## Start with an agent

**Copy for agent** copies the [plain-text guide](https://nearbycoder.github.io/crude/llms.txt)
to your clipboard. Paste it into a coding agent and describe the UI you want.
For example, ask it to build a settings panel with a mute switch and compare
the JSON after a tap and after keyboard activation.

The [quick start](https://nearbycoder.github.io/crude/#quickstart) also
offers **Copy commands** for macOS on Apple silicon and Linux on x64 or ARM64. Run the
block in Bash from an empty directory. It creates sibling clones, verifies
the locked compiler and writes `crude/out/console.png`. If the browser
blocks clipboard access, copy the selected text manually. The guide and
commands are readable with JavaScript disabled.

Choose [Mac apps](https://nearbycoder.github.io/crude/#macos) to describe
your app and pick its views. **Copy Mac brief** includes your choices, the
locked compiler, the [omac quick start](macos.md#start-a-project-with-omac),
the [Cadence](macos.md) build and launch steps and a test plan. Your idea stays in the page until you copy it. **Copy commands** copies
just the Apple silicon build. Both texts come from the Mac section of
[llms.txt](../llms.txt). The native app runs on your Mac, separately from
the browser demos.

## Explore examples

For an application that uses the browser's own text input and keyboard
controls, open [Daybook](https://nearbycoder.github.io/crude/daybook/).
It is a separate, self-contained [notebook](../examples/daybook/) built
with the same pinned Oil toolchain. Its entries stay in the browser.
Export a backup before switching browsers, origins or devices.

- Click or tap inside a demo and use the keys described in its guide.
  F1 moves focus to the replay controls. Escape cancels a drag or closes
  the viewer. Use **Keys** to send Escape to the example itself, type on
  touch devices or try arrows, Tab and Enter.
- Every card opens a [high-resolution example](hd.md). The
  [Showcases filter](https://nearbycoder.github.io/crude/?category=Showcases)
  groups ten full-size designs, including Liquid metal from Graphics.
  **Full size** displays one canvas pixel per CSS
  pixel. **Fit view** returns to the responsive preview. Use **PNG** to
  export the current Oil frame at native size.
- **Walkthrough** offers five extra scenarios on each of 40 demos.
  Choose one, then use **Replay** or **Step**. The same sequences are
  [available as native commands](../tests/interactions.txt).
- **Replay** starts from a fresh instance and plays the recorded inputs.
  **Step** advances one input. Select a step to reconstruct its state.
  The delays between steps make the actions readable. Only recorded
  `at` events advance the example's virtual clock during replay.
- **UI tree** shows the current Oil accessibility JSON. This is an
  inspector. The canvas has no per-control DOM accessibility bridge.
- **Renderer** selects WebGPU, WebGL 2 or Oil software rendering without
  resetting the example. Automatic selection tries them in that order.
  The active backend appears below the menu. Hardware acceleration
  depends on the device and browser. Software WebGPU adapters also work.

Oil handles all scene input, layout, model state, drawing and tree output.
The browser hosts the canvas, time, input and display through standard APIs.
The [material lab](material.md) evaluates its finishes in fragment shaders
on the GPU paths. Other scenes present their Oil RGB output through a
texture or a 2D canvas. The web gallery scales the canvas to the viewer.
The catalog records physical `width` and `height` and the number of output
pixels per logical unit in `pixelRatio`. Pointer input goes through the
canvas bounds and that ratio. Tree bounds and replays stay in logical units.
The browser keeps input text local and runs independently of the X11
inspector. Each Wasm instance has an 8 MiB byte snapshot
arena. Pointer phases use static Oil strings so a long drag leaves this
space available for text input. Reset the demo to release its state.

The viewer keeps up to eight compiled modules. Opening a demo gives it a
fresh instance. Each input updates its model immediately, and inputs in the
same display frame share a paint. The builder marks literal no-op clock
hooks in the catalog so static demos can sleep between events. Replays use
the recorded clock even when stepping through an animated example.

## Build and check

Start with the [Linux build prerequisites](../README.md#build) and add
Python 3 and Node.js. The builder extracts the Linux seed, fixed-point
library and [Oil 0.4.2 Wasm compiler](https://github.com/nearbycoder/oil/tree/v0.4.2/bootstrap/targets/wasm)
from the commit in [oil.lock](../oil.lock). Set `OIL_HOME` to the Oil
Git repository if it is outside `../oil`. The gallery footer shows the
first eight characters of that commit. Follow the link for the
[full published revision](https://nearbycoder.github.io/crude/oil.lock).

Edit [llms.txt](../llms.txt) to update the agent guide. Its Bash block
supplies the homepage commands. A locked build adds the exact Oil revision,
reads the version from the same snapshot and pins the Oil documentation
links. A local build with an unverified compiler omits the version and
revision. The page embeds its copy of the guide so copying needs no
network request.

```sh
tools/pages.sh
```

The command prints the new static directory under `out/`. By default it
builds up to four demos at a time and writes the catalog in manifest order.
Set `CRUDE_BUILD_JOBS=1` for a serial build on a memory-constrained host.
The [performance guide](performance.md) explains how to compare two builds.

The builder reads the pinned compiler sources and seeds from Git without
changing Oil. Use
[the upgrade check](oil.md) to compare a candidate with the current pin.
For a one-off build from a working tree, set `OIL_HOME` to that tree and
run `python3 tools/pages.py out/my-build` with a new destination.
The revision link is omitted for source checkouts and compiler overrides.
Navigation and assets use relative paths. Canonical links and social
metadata use the public gallery URL set by `SITE` in [the builder](../tools/pages.py).

[The builder](../tools/pages.py) checks the [catalog](../site/catalog.txt)
against the manifest, builds a one-scene registry for each Wasm module
and losslessly recompresses native PNG previews. Content hashes in the
URLs keep cached scripts, catalog data, previews and modules in sync.
[The Node test](../tests/pages.mjs) checks each module. Both its initial
and final replay frames must match all native RGB bytes and tree fields.
The builder repeats this check for all 200 walkthroughs. The initial frame
of every 2× scene must also contain detail within its 2 × 2 sample blocks.
Refusing input must leave the native tree unchanged apart from recorded
clock ticks.
Standalone switches, list and slider examples have small adapters in
`site/`. The native and browser drivers share the same models and painters.

For optional browser verification, use Playwright with Chromium and run
`node tests/pages-browser.mjs PATH_TO_PUBLIC`. Set `PLAYWRIGHT_MODULE`
to an installed Playwright ES module or `CHROMIUM` to a particular
executable as needed. This test intercepts requests locally and exercises
both GPU APIs using Chromium's software drivers, including fragment
readback, renderer changes, input, replay and mobile navigation.

## Publish

Maintainers can run `tools/pages.sh --publish` from the committed revision
to rebuild, verify and push the generated site to the dedicated `gh-pages`
branch. GitHub Pages serves that branch at its root. Publishing preserves
the previous site commit and does not switch the current checkout.
Changes on main reach the public gallery on the next publish.
