# Terminal apps

Run **Studio** to try an animated mixer, a three-channel scope, a searchable
command menu and a live Markdown pane. It shares the [Studio controls](../examples/semantics.oil)
with the window and browser gallery. Signal graphics are synthetic. The app
doesn't use an audio device.

## Run locally

Start with sibling [Oil](https://github.com/nearbycoder/oil) and Crude
checkouts on Linux x64, Linux ARM64 or an Apple silicon Mac. The build
reads the Git commit in [oil.lock](../oil.lock). See [Toolchain setup](oil.md)
if you already keep Oil elsewhere.

```bash
git clone https://github.com/nearbycoder/oil.git
git clone https://github.com/nearbycoder/crude.git
cd crude
tools/build-tui.sh out/studio
out/studio/run
```

Use a new destination for each build. Try **F** to see the scope, **V** to
enter a volume and **A** to freeze the signal. **Q** exits. The app fits a
36 × 13 terminal and uses two panes at 80 columns. The spectrum needs
17 rows in two panes or 22 rows when stacked. The scope works at the minimum
size. Live displays are capped at 400 × 150 cells.

## Run over SSH

Build once, then copy the entire directory to a machine you use. Replace
`myhost` with your SSH host alias. Run these commands from the Crude checkout.

```bash
tools/build-tui.sh --portable out/terminal
scp -r out/terminal myhost:
ssh -t myhost './terminal/run'
```

The portable bundle selects Linux x64, Linux ARM64 or macOS ARM64 on the
destination. The remote host needs Bash and standard shell tools including
`stty`. Oil, a display server and a package installation are unnecessary.
For a smaller single-platform bundle, use e.g.
`TUI_TARGET=linux-arm64 tools/build-tui.sh out/arm-terminal`.

- Give the SSH command a pseudo-terminal with `-t`. Inside an existing
  interactive SSH session, just run `./terminal/run`.
- Use `--no-mouse` to keep local text selection. Use `--no-sync` if a
  multiplexer mishandles synchronized output. `--no-color` or a nonempty
  `NO_COLOR` keeps bold and reverse video.
- A non-UTF-8 locale selects ASCII symbols. Override with `--utf8` or
  `--ascii`. For `TERM=dumb` use `--text` with redirected input.
- SSH sessions allow 300 ms for a lone Escape, compared with 50 ms locally.
  `--remote` also enables this in sessions without SSH environment variables.
  Completed key and pointer sequences dispatch immediately.
- The app starts at **144 Hz**. For a slow link try `--fps=60` or
  `--paused`. `--reduced-motion` disables signal motion and easing.
  The renderer sends only changed spans. A stationary frame sends no bytes.

The launcher saves the terminal settings, starts a private temporary
directory, tracks window changes and restores the original screen, cursor
and tty settings on exit, including handled interruptions. A forced kill
of the launcher can't run cleanup. If a shell remains in raw mode, type
`stty sane` and press Ctrl-J, then run `reset`.

## Controls and streaming

| Input | Action |
| --- | --- |
| Tab, Shift-Tab | Move focus past the disabled safety limit |
| Enter or Space | Toggle monitoring or activate reset. Enter on Volume opens a prompt |
| Arrow keys, Home, End | Adjust the focused slider or jump to its limits |
| V, then a number and Enter | Apply 0–100, rounded to a step of five |
| M, R | Toggle the monitor or restore 25% |
| F, A | Switch between mixer and scope, play or pause the signal |
| / or Ctrl-P | Search commands. Navigate with arrows, Tab or wheel and confirm with Enter |
| Left, Right, Backspace, Delete, Ctrl-A, Ctrl-E, Ctrl-U | Edit the current input, move to either end or clear it |
| Click, drag, wheel | Activate a row, adjust the slider or scroll the notes |
| Escape | Close a prompt, cancel a drag or return from the scope or help |
| Page Up, Page Down, S | Scroll notes, resume following or replay the built-in stream |
| ? or F1, Ctrl-L | Show shortcuts or force a full repaint |
| Q, Ctrl-C, Ctrl-D | Quit. In a text input Q types a letter |

In a terminal with bracketed paste, pasted input is text. A pasted newline
becomes a space. It never submits the field or runs a command. Pointer
capture rolls back when the window loses focus or changes size.

Pipe a response or log to `--stream` from an interactive shell. The launcher
keeps the controlling terminal available for keys, pointer events and resize.
Over SSH, run the producer on the remote side of the connection.

```bash
{ printf '# Build\n\n**Compiling**\n'; sleep 1; printf -- '- Ready\n'; } | out/studio/run --stream
ssh -t myhost 'printf "# Remote build\n- Ready\n" | ./terminal/run --stream'
```

Studio bounds the private input spool at 64 KiB and reports completion,
truncation or a read error in the notes header. Larger producers may see a
closed pipe. The renderer supports headings, bullets, emphasis, inline code
and fenced code with Oil highlighting. It treats incoming control sequences
as text. The editor works in Unicode scalars, with ASCII case-insensitive
search. Widths for CJK and emoji are approximate. Combining marks, complex
scripts and bidirectional layout have limited support.

## Replay and measure

Replay uses the same input decoder. Supply terminal bytes up to EOF and
choose plain text, an ANSI frame or JSON. Dimensions default to 80 × 24.
Use `--deny` last to reject input. `--at` samples milliseconds after the
input and accepts up to one day. Headless Studio starts paused, so send
`a` to sample motion.

```bash
printf '\t\033[C' | out/studio/run --tree
printf '/vol\r43\r' | out/studio/run --text 100 30
printf 'fa' | out/studio/run --text 100 30 --at 350
printf 'm' | out/studio/run --tree --deny
out/studio/run --bench 2000 120 40
```

The tree keeps Studio's stable IDs, focus, values and logical gallery
bounds. Each process has its own state. Terminal-only overlays, notes and
animation phases are presentation state. Matching actions yield the same
control tree as `gallery tree semantics`.

The benchmark paints real animation frames on a deterministic timeline
and runs the UTF-8 encoder and diff without the final terminal write.
It reports paint and encode times, total bytes, changed frames, worst
frame time and the count over the 8.33 ms budget for 120 FPS.
Elapsed times are measured with a monotonic clock. Live playback accepts
`--fps=1` through `--fps=240` and advances from a fixed epoch. It skips
expired deadlines after a delayed write.

Run the tests to measure actual delivery. The loopback check needs
OpenSSH client and server tools and an unprivileged account. It uses
disposable keys and one loopback connection at a time. No existing SSH
service or user configuration is changed.

```bash
tests/tui.sh
TUI_SSH=1 TUI_MIN_FPS=120 tests/tui.sh
```

The live measurements count complete synchronized frames received by a
pseudo-terminal. They include input, resize and exit checks. The optional
minimum applies to average delivered updates per second. The terminal
emulator, network and monitor determine visible refresh and can introduce
longer individual frame gaps.

## Write a terminal app

Start with [the counter](../examples/terminal/counter.oil). It shows
click capture, keyboard activation, cancellation and headless inspection.

```bash
tools/build-tui.sh out/counter examples/terminal/counter.oil
printf ' \r' | out/counter/run --tree
out/counter/run
```

Pass your own Oil files after the new directory, in dependency order.
Implement the following callbacks. [Studio](../examples/terminal/studio.oil)
shows how to adapt a shared reducer without forwarding an action twice.

| Callback | Contract |
| --- | --- |
| `terminal_setup()` | Initialize the model and any caller-owned storage |
| `terminal_resize(screen)` | Recalculate layout and cancel active capture |
| `terminal_event(kind, decoder, allowed) -> result` | Check permission before mutation. Return `ok(0)` for no change, `ok(1)` for repaint, `ok(2)` to quit or `err(code)` for rejection |
| `terminal_tick(now_ns) -> bool` | Sample elapsed nanoseconds. Return true to request another frame, false to sleep until input or an update |
| `terminal_frame(screen)` | Paint the cleared grid. Use the same zero-based rectangles for hit testing |
| `terminal_stream(data, count, status)` | Read the cumulative byte cells. Status 0 means reading, 1 complete, 2 truncated and 3 failed |
| `terminal_tree()` | Write one JSON document to stdout for `--tree` |

The [host](../src/tui_host.oil) reserves cells `[980000,1265536)`.
The [screen](../src/tui.oil) uses two planes and a 4 KiB buffer.
`tui_cells(w,h)` sizes a standalone screen. The [decoder](../src/tui_input.oil)
uses 24 cells. A [line editor](../src/tui_widgets.oil) uses `3 + capacity`
cells. [Markdown](../src/tui_markdown.oil) needs a separate `4 + byteCount`
cells. Keep all buffers disjoint. Draw ASCII with `tui_label`, UTF-8 byte
cells with `tui_span` and high-resolution traces with `tui_dot` and
`tui_trace`. Each trace cell has two horizontal and four vertical samples.

The [build](../tools/build-tui.sh) compiles a private terminal target from
the locked Oil sources in scratch space. The [Linux adapter](../tools/terminal/linux.oil)
waits for stdin with a bounded poll. The [Apple silicon adapter](../tools/terminal/darwin.oil)
uses the Mach timebase and [Darwin event timers](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/event.h).
These bindings cover timing and readiness until the shared toolchain
provides the same operations. The checkout and installed seeds are unchanged.
All rendering, interaction, layout, animation and stream processing run in Oil.
