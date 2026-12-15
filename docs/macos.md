# Build a native Mac app with Crude

## Start a shared desktop app

For an app with custom components, use [Shoal](workspace.md). From the
Crude root with a sibling Oil clone, run
`tools/build-workspace.sh out/Shoal.app` and `open out/Shoal.app`.
The [same Oil sources](../examples/workspace/sources.txt) build on both
platforms. Change the workspace model, view and event handlers together.
Keep OS code limited to presenting the surface, forwarding input and
providing system services. Run the [native and replay checks](workspace.md#verify)
before extending the app.

## Native control examples

[Plan a Mac app with an agent](https://nearbycoder.github.io/crude/#macos),
start a project with the official `omac` driver or build
[Cadence](../examples/macos/) directly. Cadence is a countdown with
a resizable AppKit window, a menu bar popover and a floating mini timer.
Start a countdown in one view and pause it in another. They share one model.
The [console quick start](https://nearbycoder.github.io/crude/#quickstart)
is a separate headless check that writes a PNG.

## Start a project with omac

Use the [Oil 0.4.2 Mac quick start](https://github.com/nearbycoder/oil/blob/v0.4.2/docs/mac-apps.md#first-window)
to install and verify `omac` on Apple silicon. With Command Line Tools and
a new project path, run these commands in the same terminal.

```sh
omac doctor
omac new Focus --template mac-app --menu-bar --crude
omac test Focus --checked
omac dev Focus --checked
```

Click **Start** and pause the countdown from the menu bar. Press Command-Q
to quit. Run `omac bundle Focus --release` for a locally signed app.
This starter includes Crude's software surface and license. You can
generate it offline without cloning either repository.

Edit `Focus/src/timer.oil` for the shared model and `Focus/mac/progress.oil`
for the Crude canvas. `omac api --appkit` lists the typed calls available
to the window. Keep the model independent of AppKit and inject time into
the tests. Review both [source locks](https://github.com/nearbycoder/oil/blob/v0.4.2/docs/mac-apps.md)
after editing the model.

## Launch the starter

Cadence adds scenes, preferences and a Crude semantics tree through its
own AppKit adapter. Use the Crude build script below for its `cocoa_*`
calls. The generated Focus project uses Oil's built-in `mac_*` interface.

Use an Apple silicon Mac running macOS 13 or later with a logged-in desktop,
Git and Xcode Command Line Tools. Check `xcrun --show-sdk-path`. If needed,
run `xcode-select --install` and finish the installer. Start Bash with
`arch -arm64 /bin/bash` if `uname -m` prints `x86_64`.

Review [Oil's seed provenance](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#verification-and-provenance).
In an empty directory, run these commands in Bash.

```sh
git clone https://github.com/nearbycoder/oil.git
git clone https://github.com/nearbycoder/crude.git
cd crude
tools/build-macos.sh out/Cadence.app
open out/Cadence.app
```

With existing clones, run the last two commands from Crude. Use a fresh
output path each time. Set `OIL_HOME` to the absolute path of an Oil Git clone
if it lives elsewhere. The [build script](../tools/build-macos.sh) extracts
the [locked revision](../oil.lock), verifies seed checksums, reproduces
`oil-macos-arm64` and builds the adapter. Apple's assembler and linker turn
the result into an arm64 app linked against system AppKit, Objective-C and
libSystem. The script ad hoc signs and verifies the local bundle. Distribution
signing, notarization and updates are separate release tasks.

## Try one complete interaction

1. Set the duration with the slider. The range is 1 to 60 whole minutes.
   A change resets the countdown and updates every visible clock.
2. Press **⌘S** to start or pause. Open **Mini** or press **⌘2**. Click the
   timer in the menu bar or press **⌘3** to open the popover.
3. Choose **Dawn**, **Tide** or **Dusk** from the scene button or **⌘J**.
   Check that all three views show the same landscape. **⌘R** resets time.
4. Close the main window. The status item keeps working. **⌘1** brings the
   window back. Quit with **⌘Q** and reopen. The app restores the duration,
   scene and paused time or running deadline from local preferences.

## Turn Cadence into your app

Start with one action you can trigger from each view. For a writing timer,
add a completed-session count to the model, save it alongside the deadline
and increment it only on the transition to zero. Test a late wake and a
second tick at zero. Both views must report exactly one completed session.

| File | Where to make the change |
| --- | --- |
| [model.oil](../examples/macos/model.oil) | Define stable IDs, key equivalents, the semantics group and the single reducer. Keep time an explicit input for replay. |
| [views.oil](../examples/macos/views.oil) | Construct native controls. Use the flex row for layout and update visible values only when they change. |
| [host.oil](../examples/macos/host.oil) | Connect actions, menus, preferences, the system titlebar and the deadline timer. |
| [main.oil](../examples/macos/main.oil) | Bind the app and window delegates, custom clock drawing and workspace notifications. |
| [Info.plist](../examples/macos/Info.plist) | Pick a unique bundle identifier so a new app has its own preferences. Keep the executable name in sync with the build script. |
| [Model tests](../tests/macos.oil) and [native checks](../examples/macos/checks.oil) | Add replay and denial cases first, then test the real controls and their accessible values. |

[The reusable bridge](../src/appkit.oil) maps each semantic key to an
accessibility identifier, the name to a label and the numeric ID to a
control tag. Keyboard equivalents live on menu items. AppKit handles pointer
hits and accessibility presses. All paths converge at `act:`, which calls
`cadence_action` once. Avoid a second gesture handler on the same button.
The slider reads its bounds and step from the same tree.

The app logic, layout, drawing and [target driver](../tools/appkit/target.oil)
are Oil. The [arm64 calling convention adapter](../tools/appkit/abi.s) connects
Oil functions to Objective-C. This is a narrow, experimental target tied to
the pinned compiler. Compile these files with the build script. Stock Oil
doesn't define the `cocoa_*` calls. The bridge expects main-thread callbacks
and exact method signatures. It uses integer handles and reserves cells
32–35 for the most recent floating-point return in thousandths. Copy those
values before sending another message. AppKit owns child views and the timer
run loop. Balance owned objects and keep borrowed pointers within their lifetime.

## Check the real Mac UI

With the Oil 0.4.2 lock, `tests/macos.sh` also generates the official
Crude project, verifies both locks and emits an ARM64 object. On a Mac
it runs the model tests and checks the app signature and bundled license.

Run `tests/macos.sh` on the Mac with Python 3. It builds a temporary bundle,
runs the model tests and launches the native executable for a smoke test and
profile. The test process uses a private in-memory preference store. These
runs need an interactive desktop. They do not request permission to drive
other applications.

- The titlebar uses a transparent unified toolbar and a trailing native
  accessory. AppKit positions its own close, minimize and zoom buttons.
  The test queries `standardWindowButton:`, converts their bounds to window
  coordinates and calls `hitTest:` at both accessory centers at two widths.
  It rounds to 1× and 2× pixel grids on the current display. Also test on
  physical displays at both scales and in full screen.
- The clock disables `allowsVibrancy`, draws system label ink on the system
  text background and retains a real text field with an accessible value.
  The test opens an NSPopover, switches its window between Aqua and Dark
  Aqua and samples the rendered clock for contrasting glyphs.
- The test activates a native button, sends an accessibility press and a
  Command-S key equivalent, and changes the duration. It checks the action
  count, synchronizes all three views, closes and reopens the window,
  invokes sleep and wake handlers and restores the saved model. It checks
  that the hidden mini timer skips updates and catches up when shown.
- Before shipping, use VoiceOver and a pointer on the actual Mac. Check
  focus order, spoken labels and time, menu bar contrast, resize, close and
  reopen, real sleep and wake, and a quit and relaunch while counting down.
  Cycle through every scene on each surface. The automated checks exercise
  the accessibility API and simulated lifecycle events.

On Linux, `tests/macos.sh` runs the portable reducer and assembles an arm64
Mach-O object with Clang. Set `QEMU_AARCH64` on x64 to compare Linux ARM64
output. [The Apple silicon workflow](../.github/workflows/macos.yml) runs
the native tests after changes to the example, bridge or compiler pin.

## Measure changing text and scenes

[The numeral cache](../src/appkit_digits.oil) asks TextKit for ten digits
and a colon once per size. Each size uses 14 cells for eleven owned
NSBezierPath outlines and three metrics. A native text field exposes
`MM:SS` while the renderer fills the cached outlines. The app uses a single
one-shot countdown timer aligned to the next visible second. Each wake
computes the remaining time from the saved deadline. Only changed visible
clocks get new strings. The views share one full-size landscape. The three
small menu thumbnails are created on first use.

One [Apple silicon runner measurement](https://github.com/nearbycoder/crude/actions/runs/49336510838)
used a 1× display and all three views open. The short idle sample includes startup work. Results
vary with the machine. The profiler samples the process about
every 100 ms. Memory columns are medians and CPU is the elapsed fraction of
one core across the interval.

| Phase | Physical footprint | Resident memory | CPU |
| --- | ---: | ---: | ---: |
| Idle, 3 seconds | 15.35 MiB | 63.64 MiB | 3.26% |
| Running, 30 seconds | 16.25 MiB | 64.64 MiB | 0.89% |
| First 18 scene changes | 15.86 MiB | 64.91 MiB | 2.09% |
| Remaining 162 changes | 15.88 MiB | 64.25 MiB | 2.64% |

The kernel reported **16.77 MiB peak physical footprint** including
transients. Settled footprint grew by **0.02 MiB** from change 18 to 180.
Run [the profiler](../tests/macos.py) through `tests/macos.sh` to collect
new measurements. Compare like hardware, display scales and window states.

For a larger example, see Pomodora's [Mac app guide](https://github.com/nearbycoder/Pomodoro/blob/main/Docs/MacApp.md)
and [performance measurements](https://github.com/nearbycoder/Pomodoro/blob/main/Docs/Performance.md).
