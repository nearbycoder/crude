# Hot reload for a keyed Crude app

Edit an Oil view while its Linux window stays open. The [Studio sample](studio.oil)
keeps the volume, monitor switch, balance, keyboard focus and an app-owned
action count. The [Oil window host](window.oil) owns the X11 connection and
pixmap. The [Oil worker](model.oil) handles input, state, layout and painting.
The Python 3.8+ watcher uses only the standard library.

## Try Studio

Start in the Crude root with the [usual build prerequisites](../../README.md#build).
The watcher extracts and verifies the compiler at [oil.lock](../../oil.lock)
from the sibling Oil repository. Set `OIL_HOME` to another Oil Git repository
or a trusted directory from `tools/oil-snapshot.sh`. With an extracted
snapshot it checks the seed hashes and uses that snapshot's own revision.
It prints the revision, Linux target and flags on stderr.

On a local [X11 or Xwayland display](../../README.md#linux-window), run

```sh
mkdir -p out
demo=$(mktemp -d "$PWD/out/reload.XXXXXXXX")
cp tools/reload/studio.oil "$demo/studio.oil"
echo "$demo/studio.oil"
number=${DISPLAY#:}
socket="/tmp/.X11-unix/X${number%%.*}"
xauth list "$DISPLAY" | awk '$2 == "MIT-MAGIC-COOKIE-1" { print $3; exit }' |
    tools/reload/dev.py --window "$socket" --cookie "$demo/studio.oil"
```

Use a trusted local display. Omit the pipe and `--cookie` if your X server
already authorizes local connections. Press Right twice, then Tab and
Space. Change `"STUDIO"` in the copy to `"LIVE"` and save. The title updates
while Volume stays at 35, Monitor stays on and focused, and Actions stays
at 3. Introduce a syntax error, then press Space again. The old code still
works. Fix the error and the next build picks up the latest state. Q or
closing the window ends the session.

For a display-free session, run the following command and edit the same
source file from another terminal.

```sh
tools/reload/dev.py --headless tools/reload/studio.oil
```

Enter one action per line. Try `right`, `tab`, `press` or `tap 180 190`.
Use `quit` or EOF to stop. Both modes emit one JSON line per change with
the event, accepted source revision, control tree and RGB SHA-256. A
`rejected` edit or `ignored` action reports the error and preserves the
last good frame. Failed checks include the compiler's `diagnostics`.

## Opt in

Pass one or more trusted Oil app files in stable order. The watcher adds
Crude surface, text, PNG, UI, widgets, list, slider and state sources, then
the worker entry point. List all app sources explicitly. Supply four functions
as in [studio.oil](studio.oil).

- `dev_schema() -> u64` identifies your model layout. Change it when the
  meaning of saved words changes.
- `dev_setup(fresh: bool)` creates the surface and a column. Initialize
  the 32 app-owned `u64` words with `dev_set(index, value)` only on a fresh
  start. On later frames `dev_get(index)` already reads the saved model.
  Give every control a distinct `control_key`.
- `dev_event(key: bytes, x: u64, y: u64) -> result` handles one input.
  Delegate keys and taps to `dev_column_event` and update the model on
  success. Returning an error discards the whole event.
- `dev_paint()` draws the restored view. Keep the hooks deterministic and
  reserve stdin and stdout for the worker protocol.

Each input runs a fresh native worker with the last successful snapshot.
The snapshot lives in watcher memory for this session. It contains the
app schema, model words and [keyed column state](../../docs/state.md).
Reserve cells 40967–48999 for this data. Reordering or relabeling a row
keeps its state. New keys start at their defaults. Removed keys expire.
Changed slider limits can clamp a value. The worker rejects a changed
schema, an incompatible snapshot format and loss of every previous key.
Restart to deliberately reset the model or change the surface size.

The watcher polls source contents, checks and builds a private copy with
`--checked`, then runs the candidate with the current snapshot. Only a
successful complete frame from unchanged sources replaces the executable
and snapshot. A failing initial build exits because no previous frame
exists. Builds run synchronously. A worker has three seconds to respond.
The preview supports one fixed surface up to 1280 × 960, a keyed column
of switches and sliders, keyboard input and primary-button taps. Drag
capture, timers, external handles and arbitrary process memory do not
survive a worker invocation.

## Verify

Run `tools/reload/verify.sh` from the Crude root. It edits a private copy,
checks successful and failed reloads, tests malformed snapshots and
confirms input remains live after rejection. With `Xvfb` on PATH or
`XVFB` set to its executable it compares actual window pixels on an
isolated authenticated display. On Linux x64 set `QEMU_AARCH64` to run
the ARM64 worker and compare its snapshot, tree and pixels with x64.
