# Keeping Crude in sync with Oil

Crude uses the [experimental Oil 0.4.2 release](https://github.com/nearbycoder/oil/blob/v0.4.2/docs/releases/v0.4.2.md).
Crude's [lock](../oil.lock) holds the full commit ID
of the tested toolchain. The native gallery, main tests and Pages builder
extract that commit's Linux and Apple silicon seeds, compiler sources,
Mac project driver sources, Windows compiler sources, fixed-point library and Wasm compiler from Git. Uncommitted edits in Oil do not affect a locked build.

## Choose a compiler

For native Windows apps, start with [Cadence in PowerShell](windows.md).
The [quick start](https://nearbycoder.github.io/crude/#quickstart) checks
both the operating system and CPU. Run `tools/oil-host.sh` from the Crude
root to see which compiler the build will run.

| Host | Oil compiler | Default output |
| --- | --- | --- |
| Apple silicon Mac | `oil-macos-arm64` | Signed ARM64 Mach-O |
| Linux x64 | `oil-linux-x64` | x64 ELF |
| Linux ARM64 | `oil-linux-arm64` | ARM64 ELF |
| Windows x64 with PowerShell | `oil-windows-x64.exe` | x64 PE |

On Apple silicon, `uname -m` should print `arm64`. If a translated shell
reports `x86_64`, start `arch -arm64 /bin/bash`. The rebuild helper uses
[Oil's macOS build](https://github.com/nearbycoder/oil/tree/v0.4.2/bootstrap/targets/macos).
Building `bootstrap/oil.oil` alone on a Mac creates a compiler for Linux.

For a new Apple silicon app, use [Oil's Mac driver](macos.md#start-a-project-with-omac).
To explore Crude's separate native adapter, follow the [Cadence starter](macos.md)
or [write a Mac app brief](https://nearbycoder.github.io/crude/#macos).
`tools/build-macos.sh out/Cadence.app` verifies the pinned Darwin compiler,
builds Crude's separate AppKit adapter and uses Apple's command line tools
to link and sign the local bundle. Run `open out/Cadence.app` to launch it.

On any of the three Bash hosts, run `tests/standalone-hd.sh` with Python 3
to check seven [headless examples](hd.md#standalone-examples). Build
[Daybook](../examples/daybook/) or [Trailbook](dom.md) for the browser.
The full gallery executable, X11 window, desktop starter, Pages build and
Oil upgrade suite require Linux.

To cross-compile, specify the **output** system as the third argument.
Run each binary on its intended system. Choose new paths for each build.

```sh
mkdir -p out
tools/build-hd.sh console out/console-mac macos-arm64
tools/build-hd.sh console out/console-linux linux-x64
tools/build-hd.sh console out/console-linux-arm linux-arm64
```

Oil also publishes a separate [Windows x64 compiler](https://github.com/nearbycoder/oil/blob/v0.4.2/docs/releases/v0.4.2.md).
The [Win32 build](windows.md) verifies the download and reproduces the
compiler from the lock. Use `tools/build-windows.sh out/Cadence.exe` to
cross-build the same GUI. For Linux-only Bash tools on Windows, use WSL 2.
[Terminal apps](terminal.md) also run over SSH to Linux or Apple silicon.
[Intel Mac support](https://github.com/nearbycoder/oil/blob/v0.4.2/docs/platform-bootstrap.md)
is experimental. Use a Linux VM or the hosted gallery on an Intel Mac.

## Update an existing installation

Start in the Crude repository after updating it. The [first build](../README.md#build)
explains the host requirements. A full Oil clone containing the locked
commit is sufficient. Fetch the published branch and release tag if
either is missing. These commands leave the Oil working tree alone.

```sh
git -C ../oil fetch origin main tag v0.4.2
git -C ../oil cat-file -t refs/tags/v0.4.2
git -C ../oil rev-parse 'refs/tags/v0.4.2^{commit}'
git -C ../oil cat-file -e "$(cat oil.lock)^{commit}"
```

The tag type is `tag`. Oil v0.4.2 resolves to
[`19422db5`](https://github.com/nearbycoder/oil/commit/19422db59d8602dc89de0fc9cdcff7ef168e0325).
Crude tests commits from Oil's public `main`, so the lock can be newer
than the release. Build from the commit in `oil.lock`. The last command
succeeds silently when it is available. Set `OIL_HOME` to the absolute
path of another Oil Git repository for the snapshot helper or release checker.

To refresh a manually built compiler without overwriting earlier binaries,
use a fresh directory and verify the rebuild against the matching seed.

```sh
mkdir -p out
build=$(mktemp -d "$PWD/out/oil.XXXXXXXX")
tools/oil-snapshot.sh "$build/toolchain"
tools/rebuild-oil.sh "$build/toolchain" "$build/oil"
```

## Desktop project driver

[Build the desktop starter](../README.md#start-a-desktop-project) with
`tools/build-driver.sh NEW_OUTPUT`. The helper reads the Oil Git repository
at `OIL_HOME` or `../oil`, exports the inputs from the lock and checks the
seed hashes before building. The resulting Linux executable includes the
counter and three Crude modules. It works offline with the host CPU.
Keep the generated `vendor/LICENSE` with copies.

Use a local `DISPLAY=:N`. If the display requires a cookie, follow the
[window setup](../README.md#linux-window) and supply it on standard
input to `odriver run PROJECT --checked -- --cookie`. The preview works
without X11. Development mode restarts the app and resets the count
after passing tests. Stop the watcher before changing dependencies.
Review a candidate from `odriver lock PROJECT` before replacing the
lock after source edits. See the [driver guide](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/tools/odriver/README.md)
for restart behavior and limits.

Run `tests/driver.sh` to regenerate the starter, check the license and
lock, run the tests and compare its preview with a build using the Crude
sources in this checkout. The watcher must reject a failed test and
render a changed color after the next passing edit without changing
the lockfile. On x64, set `QEMU_AARCH64` to repeat the
source rendering on Linux ARM64.

## Run an individual test

The component guides use `./oil` and `out/toolchain` from the first build.
When using the fresh directory above, substitute `"$build/oil"` and
`"$build/toolchain"`. For a test that compiles multiple programs, keep
its libraries and compilers together. Limit overrides to that command.

```sh
OIL="$build/oil" OIL_HOME="$build/toolchain" \
  OIL_ARM64="$build/toolchain/bootstrap/seeds/oil-linux-arm64" tests/forms.sh
```

With no overrides, `tools/build-gallery.sh`, `tools/build-hd.sh`,
`tests/verify.sh` and `tests/rune.sh` select the lock automatically.
For these native commands, setting `OIL_HOME` selects a **source directory**
and setting `OIL` selects a compiler. Unset `OIL`, `OIL_ARM64` and
`OIL_HOME` to restore the defaults. For `tools/pages.sh`,
`tools/check-oil.sh`, `tools/build-driver.sh`, `tests/driver.sh` and
`tools/oil-snapshot.sh`, `OIL_HOME` always
selects a **Git repository**.

## Check a candidate

Start from a trusted Oil clone with both revisions available. To verify
the 0.4.2 release, compare both IDs with the published Git references.
The line ending in `^{}` names the commit the tag points to. Use the full commit
ID for both the check and the update.

```sh
git ls-remote https://github.com/nearbycoder/oil.git refs/tags/v0.4.2 'refs/tags/v0.4.2^{}'
git -C ../oil rev-parse --verify refs/tags/v0.4.2
revision=$(git -C ../oil rev-parse --verify 'refs/tags/v0.4.2^{commit}')
printf '%s\n' "$revision"
tools/check-oil.sh "$revision"
```

For a development update, fetch once and resolve the result before
starting the comparison.

```sh
git -C ../oil fetch origin main
revision=$(git -C ../oil rev-parse --verify 'FETCH_HEAD^{commit}')
tools/check-oil.sh "$revision"
```

Omit the revision to test the sibling's committed HEAD. Set `OIL_HOME`
to another Git clone if needed. The checker resolves the requested
revision once, ignores compiler overrides and works in temporary
directories. It needs the [Pages build tools](pages.md#build-and-check)
plus `sha256sum` and Clang with the arm64 Mach-O assembler.

1. Verify the seed checksums and rebuild both Linux compilers from the
   candidate's own source. When present, reproduce the Apple silicon
   compiler, cross-build the console, test the Cadence reducer and assemble
   the AppKit object. For Oil 0.4.2 and newer, verify both locks of the
   generated `omac` Crude app and emit its ARM64 object too.
   The [Mac workflow](../.github/workflows/macos.yml)
   links and launches the native app when the lock changes. Cross-build the
   Windows starter and verify its GUI subsystem, imports and DPI manifest.
   The [Windows workflow](../.github/workflows/windows.yml) reproduces the
   Windows compiler and exercises native controls. Run the desktop starter
   check when available. A lock update cannot remove the Apple silicon
   seed, the Windows compiler or either installed app starter.
2. Build Crude with each revision. Compare native and Wasm pixel hashes and
   accessibility trees at setup, after replay and after each walkthrough.
   Run the candidate Wasm again against the locked native results. This
   catches changes shared by both new backends. The same Crude sources
   supply both sides of the comparison.
3. Run [the native suite](../tests/verify.sh),
   [browser control parity](../tests/dom.sh) and the
   [hot reload checks](../tools/reload/verify.sh). Include the optional
   comparisons selected below. Any failure stops the update.

| Environment | Additional coverage |
|---|---|
| `QEMU_AARCH64` | Execute Linux ARM64 tests on x64. Compare Apple silicon PNGs via Oil's Linux syscall adapter. Native macOS launch needs a separate Mac run. Set `LD_LIBRARY_PATH` if the emulator needs local libraries. |
| `TUI_SSH=1` | Exercise Studio through OpenSSH loopback. Set `TUI_MIN_FPS=120` to also require 120 complete terminal updates per second on average. |
| `XVFB` | Exercise window input, readback and inspection on an isolated X server. |
| `PLAYWRIGHT_MODULE` or `CHROMIUM` | Run the browser suite with Playwright and Chromium, including WebGPU and WebGL 2 readback. |
| `RUNE` | Run [the reference comparisons](rune.md#reference-checks) using a clean Rune checkout at d14c951 and the Rust test tools. |

The checker reports skipped suites. Review Oil changes before using its
seeds. Checksums and self-builds establish consistency. See [Oil's
provenance notes](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#verification-and-provenance)
for independent verification.

## Advance the lock

```sh
tools/check-oil.sh --update "$revision"
git diff -- oil.lock
```

This runs the checks before writing the lock. It requires a descendant
of the current pin and skips revisions that leave the compiler, seeds,
fixed library, desktop driver inputs, macOS, Windows and Wasm targets unchanged. It leaves commits and
[publication](pages.md#publish) to the maintainer. When a comparison
fails, keep the last tested revision and investigate the first failing
scene or generated test. The [offline tests](../tests/oil.sh) simulate
local edits, an annotated tag, a damaged seed, unchanged inputs and a
rollback attempt in temporary Git repositories.

After committing and pushing the tested revision, run
`tools/pages.sh --publish`. Compare the [published lock](https://nearbycoder.github.io/crude/oil.lock)
with `oil.lock` after GitHub Pages finishes deploying. The scheduled
maintenance check tracks Oil's public `main` every six hours and defers
when Crude has local edits. It runs separately from the repository.

## Signed positions

On Linux and Wasm, use `cell_i64` and `put_cell_i64` for positions and
offsets that can cross zero. Reserve the slot in your own scene's workspace.
The index is unsigned. The value is a signed 64-bit integer. The two
accessors share storage with `cell` and `put_cell`.

This helper mirrors a horizontal offset. It leaves the slot unchanged if
the reflected value would exceed the signed range.

```oil
fn mirror_x(slot: u64[0..=4194303]) -> bool needs { native } {
    let x = cell_i64(slot);
    if x == -9223372036854775808 {
        false
    } else {
        let reflected = put_cell_i64(slot, -x);
        true
    }
}
```

Try [rotating a point in the browser](https://nearbycoder.github.io/oil/lab/?example=turn)
or run [the two-cell example](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/tests/signed-native/coordinates.oil).
For fractional controls, see [Pitch Lab](precision.md).

## Shared language limits

The [native compiler](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/README.md#implementation-boundaries)
accepts up to 4 MiB of combined source and 1,048,576 token slots. The
[Wasm compiler in runtime mode](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/targets/wasm/README.md#runtime-checks-and-crude-integration)
accepts 256 KiB and 1,024 functions per module. Include dependencies
when checking a new example. The gallery builds one Wasm module per
demo and one combined native executable.

Linux and Wasm preserve all 64 bits of a numeric `result` payload between
Oil functions. A local `result<u64, u64>` uses two slots, one for the tag
and one for the payload. Wider payloads occupy more slots. Both compilers
allow 64 slots per function. Wasm counts the peak number of slots of
each type separately, including temporaries.
Split large fixtures into functions to release slots between phases, as
in the [keyed view tests](../tests/keyed_reference.py).

The [gallery host](../site/host.oil) handles results inside Oil and
writes a status code to cell 69 for JavaScript. If you export a function
that passes a `result` directly to JavaScript, the default Wasm interface
packs the tag and a 63-bit payload into one word. Use
[`--wide-results`](https://github.com/nearbycoder/oil/blob/v0.4.2/bootstrap/targets/wasm/README.md#result-abi)
to pass the tag and full payload separately.
