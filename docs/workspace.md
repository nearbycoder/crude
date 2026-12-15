# Shoal, one Crude desktop on macOS and Windows

Shoal is a runnable three-pane workspace. Type a draft, switch spaces, expand a tool result, load earlier messages and watch a reply arrive while you read. Both windows run [the same Oil sources](../examples/workspace/sources.txt). You can replay their input and inspect the resulting UI without a window server.

[![Shoal with a session sidebar, chat and resource inspector on macOS](../examples/workspace/macos.png)](../examples/workspace/macos.png)

[Windows at 200%](../examples/workspace/windows.png) · [Mac at 2×](../examples/workspace/macos.png) · [Native test workflow](../.github/workflows/workspace.yml)

## Build and run

Use Git to put the two repositories next to each other. Run the following from their parent directory if you need both clones.

```sh
git clone https://github.com/nearbycoder/oil.git
git clone https://github.com/nearbycoder/crude.git
cd crude
```

Start in the Crude root for all remaining commands. The builders use the commit in [oil.lock](../oil.lock). For another Oil clone, set `OIL_HOME` to the absolute path of its Git repository. Use new output paths and leave `CRUDE_TEST_DIR` unset for interactive builds.

### Apple silicon

On macOS 13 or later with Xcode Command Line Tools, run

```sh
tools/build-workspace.sh out/Shoal.app
open out/Shoal.app
```

The builder reproduces the Oil compiler, builds the worker, compiles the AppKit presenter and signs the app locally. The bundle includes `Contents/MacOS/ShoalCore`. This is a development signature.

### Windows x64

Use PowerShell, Git, tar.exe and the system .NET Framework 4.8 with WPF and its C# compiler on Windows 10 or 11.

```powershell
./tools/build-windows.ps1 -Workspace out/Shoal.exe
./out/Shoal.exe
```

Keep `ShoalCore.exe` next to `Shoal.exe`. The builder checks the downloaded compiler against the locked release and reproduces it. Use `-Compiler PATH` with a matching local download for an offline build. The resulting app is unsigned. Omitting `-Workspace` builds the separate Cadence example.

## Try the workspace

Use Command on macOS or Ctrl on Windows for the shortcuts below.

| Task | Interaction |
| --- | --- |
| Find a session | Press Command/Ctrl+F, type `#1000`, press Down and Enter. Escape clears a focused filter. |
| Organize sessions | Collapse folder headings. Drag a session onto another or use Option/Alt+Up or Down. The space button above the list switches between two independent collections. |
| Resize | Drag either separator, press Escape to roll back, or focus a separator and use Left/Right. Hover over a separator to see its resize cursor. At small widths, List and Attach open the corresponding pane as an overlay. |
| Navigate | Command/Ctrl+1, 2 or 3 selects Chat, Files or Diff. Tab and Shift+Tab traverse visible controls. Right-click opens a context menu. Try Clear draft and cancel the confirmation. |
| Read history | Scroll up, open Command/Ctrl+K, type `earlier` and press Enter. Repeat with `stream`. The top row and offset stay anchored. Select Latest to resume following the end. |
| Inspect a message | Expand Inspect soundings. Click the route map to reveal North Sound.geojson in Resources. Drag across the text of a message to select, then copy. Command/Ctrl+A selects the focused message. |
| Write | Click the composer. Shift+Enter inserts a newline and Enter submits. Use Shift+arrows to select, Option/Ctrl+arrows or Backspace for words, and Command/Ctrl+A, C, X, V, Z and Shift+Z for editing. Scrolling over the editor moves through its lines before scrolling history. |
| Attach | Search or filter the resource table. Select a row, check the details, then attach it. Click the chip to detach. Every seventh item is read-only. |

On normal close the app saves both preferred widths, space, session, attachment and the active draft as plain JSON in `~/Library/Application Support/Crude/Shoal/workspace.json` or `%LOCALAPPDATA%\Crude\Shoal\workspace.json`. Other drafts, posted messages and reordering stay in memory for the current run. Use fixture data only.

## Reuse the desktop

Start with [main.oil](../examples/workspace/main.oil). Initialize once, read one event, update state once and emit one frame. The process boundary lets the installed Oil executable run under a test driver or an interactive host.

- [model.oil](../examples/workspace/model.oil) owns state and measurement. Keep stable IDs scoped to their space and session. The virtual list stores heights and keyed offsets. Rebuild on wrap-width or collection changes and remeasure a single row for a chunk or an expansion.
- [view.oil](../examples/workspace/view.oil) draws the visible rows and registers the same rectangles with the semantic tree. [frame.oil](../src/desktop/frame.oil) supplies `desk_begin`, `desk_box`, `desk_run`, `desk_clip`, `desk_pop`, `desk_node`, `desk_tree` and `desk_end`. Pair each clip with a pop. The frame supports one active scroll origin. [atlas.oil](../examples/workspace/atlas.oil) draws the map and icons using the same vector path primitive on both hosts.
- [events.oil](../examples/workspace/events.oil) uses `desk_hit`, `desk_find` and `desk_tab` for input, focus and capture. During a modal interaction only the overlay accepts actions. Use the current generation for accessibility dispatch.
- [composer.oil](../src/desktop/composer.oil) uses the Crude grapheme editor. Use `dc_load` when changing documents, `dc_insert` for validated commits, `dc_key` for navigation and edits, `dc_layout` to update caret stops and `dc_draw` to paint. Draft selection offsets on the wire are UTF-8 bytes. Preedit stays separate until commit.
- [Presenter.m](../tools/desktop/Presenter.m) uses one flipped AppKit view, NSTextInputClient and virtual accessibility elements. [Presenter.cs](../tools/desktop/Presenter.cs) uses one WPF FrameworkElement, text composition events and virtual UI Automation peers. Hosts provide the window and titlebar, native text and drawing primitives, OS input, clipboard, storage and scheduling. Keep product controls and decisions in Oil.

The example reserves fixed cell ranges for a single worker. Check the constants at the top of each module before combining with another program. Frame metadata, text scratch and nodes share the low 200000 cells with the sample. Frame output uses 750000 cells starting at 3400000. The composer uses 210000–270005. List, draft and message storage starts at 300000. Keep new allocations disjoint. The frame supports 1,000 visible nodes. The viewport clamps to 420–3840 by 440–2160 logical units.

### Desktop protocol v1

Write six unsigned 32-bit decimal fields separated by single spaces, `kind a b c d n`, then LF and exactly `n` bytes of valid UTF-8 with no NUL (0–4096 bytes). Send zero for unused fields. There is no payload terminator. Read one JSON line before sending the next event. Close stdin to stop. The local worker treats malformed input as a protocol error.

| Kind | Fields starting at a | Purpose |
| --- | --- | --- |
| 1 | width, height | Resize in logical units |
| 2, 3, 4 | x, y, modifiers | Pointer down, drag, up |
| 5 | x, y, down, distance | Scroll with positive distance and direction bit |
| 6 | key, modifiers | Virtual key code. Modifier bits are 1 Shift, 2 Command/Ctrl, 4 Option/Alt |
| 7, 8 | payload | Committed text or marked text. Empty marked text cancels preedit |
| 9 | x, y | Context menu |
| 10 | node ID, generation, action | Activate 0, focus 1, set text 2 with payload |
| 11 | space, session, revision, status | Apply a newer status 0–2 in the active space |
| 12 | space, session, revision, sequence | Append a stream chunk. Empty payload finishes |
| 13, 14 | left, right, space, session + draft, then attachment ID | Optional startup restore on the first two events |
| 15, 16 | none for 15, stream fields for 16 | Cancel capture or advance the local stream fixture |
| 17 | x, y, leave, permit reuse | Update hover and cursor without taking focus. With reuse enabled, an unchanged hit can return `{"version":1,"reuse":1}`. Keep the preceding frame and skip effects in that case |

Each frame includes `hover`, `cursor` (0 arrow, 1 hand, 2 text, 3 horizontal resize), `generation`, `width`, `height`, `ops`, `nodes`, `focus`, `state`, `service`, `copy`, `selection`, `caret` and diagnostic fields for scroll, anchor, follow and modal state. Draw operations in order, with a top-left origin. Operation 0 carries x, y, width, height, radius, RGB24 and optional opacity from 0 to 255. Operation 1 carries the same rectangle, font size, style, RGB24 and text. Style flags 1, 2, 4, 8 and 16 select semibold, fixed advance, center, right alignment and fitting to the specified span. Operation 2 clips to a rectangle and 3 restores the previous clip. Operation 4 carries a rectangle, view box width and height, stroke in tenths of a logical unit (0 fills), RGB24 and a path using absolute M, L, C and Z commands. Keep paths in trusted Oil code.

A node is `[id,role,x,y,width,height,flags,name,value]`. Roles 1–7 are button, text field, option, document, separator, tab and heading. Flag bits 1, 2 and 4 mean disabled, selected and read-only. Node 3 is the composer, 14 and 15 are separators, 3000 + resource ID identifies a resource, 10000 + session ID a session and 50000 + message key a message. Use the frame generation with these IDs. A recycled ID from an old frame cannot activate a new target.

### Connect services

[effects.oil](../src/desktop/effects.oil) defines the cancellable operation boundary. [Tests](../tests/workspace.oil) exercise all five kinds. The example uses only the local timer stream. Treat the map, times, files and soundings as illustrations. Networking, identity, credential storage, native file dialogs and drag-and-drop need application adapters.

1. Reserve six cells per independent slot. Call `desk_request(slot, kind, scope, object, handle)` and expose `desk_service(slot)` in the frame. Kinds 1–5 request HTTP, stream, system sign-in, vault read and vault write. Use an opaque handle for adapter-owned data. Keep credentials out of the frame and draft file.
2. The slot emits `[]` or `[revision,kind,scope,object,handle,nextSequence]`. Start work once per new revision. When it disappears or changes, cancel the prior operation. Call `desk_cancel(slot)` on scope changes. Dispatch network work asynchronously. Queue completions on the main loop using dispatch_async or Dispatcher.BeginInvoke. The UI thread performs one synchronous local worker exchange per input.
3. Post ordered stream chunks as kind 12 starting at sequence zero. Wire other completions to corresponding application events. Use `desk_accept(slot,scope,object,revision,sequence,finished)` before mutating state. It rejects duplicate, skipped, superseded, cancelled and wrong-object results. Only streams accept intermediate results. Clear slots when the window closes.

For a registered desktop client use the [native OAuth authorization code flow with PKCE](https://www.rfc-editor.org/rfc/rfc8252). On Windows use the system browser, a registered loopback redirect on an IP literal with an ephemeral port, and check the state and callback before exchanging the code. Store tokens in [Windows Credential Manager](https://learn.microsoft.com/en-us/windows/win32/api/wincred/nf-wincred-credwritew). On macOS use [ASWebAuthenticationSession](https://developer.apple.com/documentation/authenticationservices/aswebauthenticationsession) with a registered callback and Keychain storage. Confirm the provider accepts each redirect and client registration. Shoal makes no login or network requests.

## Verify

On Linux or Apple silicon, use the ordinary worker with Python 3. Set `QEMU_AARCH64` to an absolute emulator path on Linux x64 to add an ARM64 comparison.

```sh
tools/build-workspace.sh out/shoal
printf '1 1120 620 0 0 0\n' | out/shoal >out/frame.json
python3 tests/workspace.py out/shoal
tests/workspace.sh
```

The following builds include test entry points. Set `CRUDE_TEST_DIR` to a fresh empty directory **before building**. Use an interactive desktop. The first process exercises the window and writes the frame and PNGs, then closes. The second verifies restored state.

On macOS run

```sh
export CRUDE_TEST_DIR="$(mktemp -d)"
tools/build-workspace.sh out/Test.app
for pass in 1 2; do out/Test.app/Contents/MacOS/Shoal || exit 1; done
python3 tests/workspace.py out/Test.app/Contents/MacOS/ShoalCore
python3 -B tests/workspace-frame.py out/Test.app/Contents/MacOS/ShoalCore "$CRUDE_TEST_DIR"
unset CRUDE_TEST_DIR
```

On Windows run

```powershell
$env:CRUDE_TEST_DIR = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))).FullName
./tools/build-windows.ps1 -Workspace out/Test.exe
./tests/workspace.ps1 out/Test.exe
python tests/workspace.py out/TestCore.exe
python -B tests/workspace-frame.py out/TestCore.exe $env:CRUDE_TEST_DIR
Remove-Item Env:CRUDE_TEST_DIR
```

## Evidence and limits

The [native run](https://github.com/nearbycoder/crude/actions/runs/49466654890) launched both desktop apps twice. Each live 1120 × 620 frame matched the installed worker replay on all 40 visible nodes and 212 operations, excluding the counter for prior events. The Python checks also sample five solid colors within four channel levels and bound the Resources heading in logical units. Mac captures use 1× and 2×. Windows captures use 96, 120, 144 and 192 DPI. Both native painters also draw the 1320 × 840 route view at 2× in an offscreen target. Its 52 nodes and 261 draw operations matched across both platforms and a separate worker replay. System fonts and emoji differ.

The replay times below cover 300 scroll events after five warmups at 1240 × 800, including worker IPC, JSON decoding and geometry assertions. They exclude native painting, display refresh and network latency. Memory is the presenter process peak during PNG capture and excludes the worker. The two OS metrics differ.

| Native runner | Median | p95 | Max | Host peak |
| --- | ---: | ---: | ---: | ---: |
| macOS 15.8.3, virtual Apple M1 | 0.811 ms | 1.584 ms | 9.212 ms | 128.1 MiB RSS |
| Windows Server 2025 x64, AMD EPYC 7763 | 1.240 ms | 1.427 ms | 1.601 ms | 125.3 MiB working set |

The fixture has 1,000 sessions and ten folder headers in each of two spaces, 80 resources and 10,000 mixed-height entries using five repeating templates with parsed Markdown, code and expandable results. Load up to 1,000 more history entries. Each process supports 256 additional messages of up to 2,048 bytes, one attachment per draft, and 16 edits of undo for the active composer. Files and Diff are illustrative views. Selection in history covers one message. Search uses up to 64 printable ASCII bytes. The editor shows three lines and approximates grapheme widths. Word movement uses whitespace. Full bidi, language-specific word boundaries and arbitrary IME replacement ranges remain open.

The native checks use synthesized AppKit events, WPF pointer handlers, routed key and text events, marked text, and direct AX/UIA calls. Before distributing, test physical keyboard layouts, real input methods and candidate placement, system clipboard, VoiceOver and Narrator reading order and editing, and moving windows between monitors. Render-target scaling alone cannot verify these interactions.

## Migration brief for a timer app

For [Pomodora](https://github.com/nearbycoder/Pomodoro), first measure the released timer and record its existing scene and accessibility behavior. Move one main-window scene into the shared view, keeping one clock, deadline, saved state and set of action IDs. Preserve the system titlebar, status item, popover, mini panel and update mechanism. Keep the existing renderer available during comparison.

Give each visible surface its own viewport, focus and generation while sharing a single reducer. Shoal currently runs one window per worker. Add explicit surface routing before moving the other views. Reuse cached numeral outlines, redraw only changed visible content and verify one action per click. Test sleep, wake, close, reopen, contrast, VoiceOver and all scenes on every surface. Compare steady memory, transient peak and CPU with the [published measurements](https://github.com/nearbycoder/Pomodoro/blob/main/Docs/Performance.md) before replacing the original rendering path.
