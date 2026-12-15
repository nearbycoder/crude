# Build a native Windows app with Crude

## Start a shared desktop app

For an app with custom components, use [Shoal](workspace.md). From the
Crude root with a sibling Oil clone, run
`./tools/build-windows.ps1 -Workspace out/Shoal.exe` and `./out/Shoal.exe`.
The [same Oil sources](../examples/workspace/sources.txt) build on both
platforms. Change the workspace model, view and event handlers together.
Keep OS code limited to presenting the surface, forwarding input and
providing system services. Run the [native and replay checks](workspace.md#verify)
before extending the app.

## Native control examples

[Plan a Windows app](https://nearbycoder.github.io/crude/#windows) or
build [Cadence](../examples/windows/) directly. The Windows and
[Mac](macos.md) versions use the same Oil countdown, semantic IDs and
flex row. Each host creates native controls and owns one timer.

## Launch Cadence

Use a Windows 10 or 11 x64 desktop with PowerShell 5.1 or newer, Git
and `tar.exe`. Start in an empty folder. Review
[Oil's seed provenance](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#verification-and-provenance)
before running the build.

```powershell
git clone https://github.com/nearbycoder/oil.git
git clone https://github.com/nearbycoder/crude.git
Set-Location crude
./tools/build-windows.ps1 out/Cadence.exe
./out/Cadence.exe
```

For existing clones run the last two commands from Crude. Use a new
output path for each build. The [PowerShell script](../tools/build-windows.ps1)
reads [oil.lock](../oil.lock) and extracts the committed Windows compiler
sources and release notes. It downloads the Windows compiler, checks its
size and SHA-256 before execution, rebuilds it byte for byte and runs the
shared model tests. It then builds the GUI adapter and the executable.
The app uses Windows system libraries. It needs no WSL, SDK, Oil
installation or separate runtime.

Supply `-OilHome C:\path\to\oil` for another Git clone. To build offline
or after the public download changes, supply `-Compiler C:\path\to\oil-windows-x64.exe`
with the matching verified release compiler. The same checks apply.
The script respects the current PowerShell execution policy.

On Linux x64, Linux ARM64 or Apple silicon with the sibling Oil checkout,
cross-build from the Crude root with `tools/build-windows.sh out/Cadence.exe`.
Move the executable to Windows to run it. Local builds are unsigned.

## Try it

- Set a duration from 1 to 60 minutes with the slider. Press **Ctrl+S**
  to start or pause and **Ctrl+R** to reset. Tab moves between controls.
  Use Space on a button and the arrow keys on the slider.
- Press **Ctrl+J** or click the current scene to cycle Dawn, Tide and Dusk.
- **Ctrl+2** toggles the floating mini timer. **Ctrl+3** or the notification
  area icon opens the menu timer. The Menu button works without a tray.
  **Ctrl+1** or a right click on the icon brings back the main window.
- Closing a secondary window hides it. Close the main window or press
  **Ctrl+Q** to quit. On a normal exit Cadence saves the scene, duration,
  remaining time and running deadline in `%LOCALAPPDATA%\Crude.Cadence.ini`.
  A missing or invalid record starts at 25 minutes. Storage is best effort.
  A running countdown includes time spent asleep or closed.

## Adapt the starter

| File | Responsibility |
| --- | --- |
| [Shared model](../examples/macos/model.oil) | Keep one reducer and stable IDs. Pass explicit milliseconds to test late ticks, pausing and restoration. |
| [Views](../examples/windows/views.oil) | Map IDs to native controls, size the row with Crude flex and cache fonts per view. |
| [Host](../examples/windows/host.oil) | Route notifications, timers, shortcuts, window messages and notification area actions. |
| [Preferences](../examples/windows/preferences.oil) | Choose an application-specific profile name, version the record and validate restored values. |
| [Startup](../examples/windows/main.oil) | Register a unique window class, run the message loop and release owned resources. |
| [Win32 helpers](../src/win32.oil) | Build native labels, position controls and convert workspace indices to addresses. |

The [private target](../tools/windows/target.oil) extends Oil's Windows
compiler in temporary files. The [ABI declarations](../tools/windows/api.oil)
are the first build input. The adapter supplies their native calls, the
four-argument window callback, GUI subsystem and a common controls and
per-monitor DPI manifest. Always use the build scripts. The stock compiler
alone treats those declarations as stubs. Use only trusted, reviewed
bindings. A native handle or pointer is an integer outside Oil's bounds
checks. Match the exact Windows ABI, keep buffers alive through the call
and allow for synchronous callbacks. This example uses short ASCII labels
converted to UTF-16 and integer or pointer arguments. It does not port the
entire Linux gallery, terminal host or a distribution pipeline to Windows.

## Verify

```powershell
./tests/windows.ps1 -App out/Cadence.exe
```

The [Windows suite](../tests/windows.ps1) targets only its own child windows
and uses a temporary profile. It checks actual native controls, keyboard
activation, a running tick, resizing, cross-window updates, clean exit and
reopening. On a cross-build host run [tests/windows.sh](../tests/windows.sh)
to inspect the PE, imports and manifest. Also check Narrator, high contrast,
tray interaction, sleep and mixed-DPI monitors on your target desktop.
