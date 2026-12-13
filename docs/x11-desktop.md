# Text, clipboard and focus in a Linux window

[Scratchpad](../tests/x11_desktop.oil) is a single-line editor with three
keyboard-accessible buttons. It uses the local [Crude X11 host](../src/x11.oil)
and optional desktop helpers. A [second Oil program](../tests/x11_reader.oil)
can report focus and state changes as plain text.

**Use public text in Scratchpad.** Its inspection data includes the whole
field. Other clients on the same display can read X window properties.
In your own application, omit sensitive values from every published field.

## Run Scratchpad

Use Bash on Linux x64 or ARM64 with an Oil checkout beside Crude. Start
from the Crude root. The [snapshot helper](../tools/oil-snapshot.sh)
checks the compiler against the revision in [oil.lock](../oil.lock).

```bash
work=$(mktemp -d)
tools/oil-snapshot.sh "$work/oil"
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
esac
oil="$work/oil/bootstrap/seeds/oil-$host"
pad=(src/{surface,hd_font,hd,png,x11,x11_text,x11_clipboard,x11_viewport,x11_access,x11_glyphs}.oil tests/x11_desktop.oil)
reader=(src/{surface,utf8,json,x11,x11_reader}.oil tests/x11_reader.oil)
"$oil" check --json --all --checked "${pad[@]}" &&
    "$oil" build --checked "${pad[@]}" -o "$work/pad" --target "$host"
"$oil" check --json --all --checked "${reader[@]}" &&
    "$oil" build --checked "${reader[@]}" -o "$work/reader" --target "$host"
"$work/pad" --preview > "$work/preview.png"
```

The preview works without a display. For a window, use a trusted local
24-bit TrueColor X11 or XWayland display such as `:0` or `:1.0`. The
optional `--cookie` flag reads 32 hex digits on standard input. If the
server already authorizes local clients, omit the pipe and this flag.

```bash
number=${DISPLAY#:}
socket="/tmp/.X11-unix/X${number%%.*}"
xauth list "$DISPLAY" | awk '$2 == "MIT-MAGIC-COOKIE-1" { print $3; exit }' |
    "$work/pad" "$socket" --cookie &
```

Type a line, use **Ctrl+C** to copy it and paste into another application.
Use **Ctrl+L** to clear the field and **Ctrl+V** to append clipboard text.
**Tab** and **Shift+Tab** skip disabled buttons. **Enter** or **Space**
activates a focused button. Press **Ctrl+Shift+U**, type `3bb` and press
**Space** for λ. **Ctrl+Q** closes the window.

## Listen for focus changes

In the same shell, run `xwininfo` and click the Scratchpad window.
The reader accepts a decimal or hexadecimal client window ID. It listens
only to that window and exits when the window closes.

```bash
wid=$(LC_ALL=C xwininfo | awk '/Window id/ { print $4; exit }')
xauth list "$DISPLAY" | awk '$2 == "MIT-MAGIC-COOKIE-1" { print $3; exit }' |
    "$work/reader" "$socket" "$wid" --cookie
```

[The reader](../src/x11_reader.oil) emits one UTF-8 line per change, such
as `Paste, button, Ctrl+V`. A repaint or resize alone stays silent. Use
its stdout as plain text for a local speech engine that accepts lines.
Treat all text as untrusted data. The reader replaces line breaks,
terminal control characters and direction overrides with spaces.
Add `--values` last to include explicitly published field values. By
default only public labels, roles, states and shortcuts are announced.

This is a read-only Crude protocol. The reader registers no AT-SPI
objects, injects no input and has no audio dependency.

## Connect an application

1. Link [x11_text](../src/x11_text.oil), [x11_clipboard](../src/x11_clipboard.oil),
   [x11_viewport](../src/x11_viewport.oil) and [x11_access](../src/x11_access.oil)
   alongside `surface.oil` and `x11.oil`. Reserve cells 63640–63999
   and 64256–65535 in addition to the X11 host's workspace.
   Cells 64000–64255 remain available to the PNG encoder.
2. Draw a fixed logical surface. Call `x_connect`, then `x_desktop_init()`
   before `x_window_limits`. Call `x_view_present()` after each paint.
3. Read one `x_desktop_packet()` per display wake. It also works with
   [x_wait_input](../src/x11_wait.oil). Keep the adapter in charge of
   replies for the connection. A call to `x_reply()` in the same loop
   could consume a keyboard or clipboard reply.
4. Inspect the current packet before issuing a request or painting.
   Sending a request reuses the packet buffer. Keep handling
   `x_closed(event)` and any second stream in the application.

| Event | Application action |
| --- | --- |
| 0 | Adapter traffic consumed. Continue the loop. |
| 2 | Handle shortcuts, navigation and text input. |
| 4, 5, 6 | Map pointer coordinates with `x_view_x()` and `x_view_y()`. |
| 10 | Focus left the window. Composition has been cancelled. Cancel active drags. |
| 12 | When `x_short(16) == 0`, call `x_view_expose()` to restore the fitted pixmap. |
| 22 | Call `x_view_configure()`. On true, present again and republish bounds. |
| 256 | A complete paste is available in `x_paste_start()`, `x_paste_size()`. |
| 257 | Conversion failed. Keep the current edit. |

The fitted viewport centers the scene and preserves its aspect ratio
with nearest-neighbor sampling. Each physical axis is capped at 4096
pixels. The scene keeps its original logical dimensions and raster
density. Use `x_view_inside()` before a hit test. Outside the fitted
area, the corresponding coordinate returns `width()` or `height()`.
For a layout that reflows on resize, see [Soundcheck](adaptive.md).

## Edit packed UTF-8

Use packed **byte** addresses for the desktop text and clipboard API.
Keep them disjoint from the host, scene and helper cells. There are eight
packed bytes per Oil cell. The helpers allocate no immutable strings
while handling edits.

- In a text field, `x_text_input()` returns the number of bytes committed
  at `x_text_start()` by the current KeyPress. Zero means no text. Consume
  a pending composition before normal shortcuts, including Enter.
  Reset with `x_text_reset()` when leaving the field.
- `x_text_pending()` includes dead accents, Compose pairs and hex input.
  For hex preedit use `x_text_hex()`, `x_text_digits()` and `x_text_code()`.
  Accept one to six digits, commit with Space or Enter, and cancel with
  Escape or Backspace.
- `x_text_append(start, size, capacity, source, count)` validates both
  spans before writing and returns the new length. Error 1 means bounds
  or capacity, error 2 means invalid UTF-8 or a disallowed single-line
  character. `x_text_backspace(start, size)` returns the byte offset before
  the last scalar without writing. For grapheme-aware editing see the
  [grapheme example](grapheme.md).
- Input covers Latin-1, direct Unicode and many legacy X keysyms, including
  Greek and Cyrillic. The server map is refreshed on MappingNotify.
  Shift, Caps Lock and the common Mod5 level-three mapping are supported.
  The 13 dead accents from grave through ogonek use Unicode composition
  where available. A missing combination yields the base and a combining
  mark. Compose covers common pairs such as `ae`, `ss` and `<3`.
  Locale-specific Compose tables, complex layouts and XIM are outside
  this core keyboard subset.
- [x11_glyphs.oil](../src/x11_glyphs.oil) extends the [HD font](hd.md)
  through `x_text_glyph(scalar, bold)`. It covers printable ASCII,
  Latin-1, Latin Extended-A, core Greek and Cyrillic, selected punctuation
  and the euro sign. Other scalars display as `?` while their bytes stay
  intact. There is no complex-script shaping or emoji renderer.

## Exchange clipboard text

`x_clipboard_copy(start, size)` snapshots up to 4096 bytes of valid,
NUL-free UTF-8. A true result means the ownership request was queued.
Check `x_clipboard_owned()` after replies arrive. Continue processing
events while serving the selection. Another owner can take over at any
time, and closing the window releases the selection.

`x_clipboard_paste()` starts an asynchronous conversion. A false result
means another request is pending. On event 256 check the original field,
selection and revision before inserting. A user can type or change focus
while the other program is responding. A new request from a timestamped
input event can replace an unanswered conversion after five seconds.

The [X11 selection protocol](https://www.x.org/releases/current/doc/xorg-docs/icccm/icccm.html)
uses a property on the requesting window for the response. This adapter
serves CLIPBOARD with TARGETS, TIMESTAMP, UTF8_STRING and
`text/plain;charset=utf-8`. It offers STRING when conversion to Latin-1
is lossless. Paste tries UTF8_STRING first and falls back to STRING on
refusal. Malformed, truncated and oversize transfers fail as a unit.
PRIMARY, MULTIPLE, INCR and clipboard persistence are unsupported.

## Publish accessible controls

After painting, call `x_access_begin(title, focused_id)`. Use zero for
no focus. For each visible control call
`x_access_control(id, role, label, keys, state)`. Include logical bounds
with `x_access_bounds(x, y, w, h)` and public text, if appropriate, with
`x_access_value(packed_start, size)`. Call `x_access_publish()` before
using the X packet for anything else.

- IDs are unique, nonzero 32-bit values. Keep them stable across paints.
  State bits are 1 disabled, 2 selected and 4 checked.
- `x_access_tab(current_id, back)` wraps through construction order,
  skipping disabled controls and labels. `x_focus_ring(x, y, w, h, ink)`
  draws a visible stroke inside the logical box. Wire button keys and
  pointer activation to the same actions.
- An invalid or disabled focus, duplicate ID, duplicate field or oversized
  document returns false before publication. Use at most 128 controls,
  255 bytes for the title and 512 bytes per role, label or shortcut.
  The complete UTF-8 JSON must fit 12,976 bytes.

The X window has a UTF-8 `_NET_WM_NAME` and a `_CRUDE_SEMANTICS`
property of type UTF8_STRING. Bounds are physical pixels relative to
the window's client area. A small document might look like this.

```json
{
  "version": 1,
  "title": "Editor",
  "focus": 7,
  "width": 480,
  "height": 248,
  "controls": [
    {
      "id": 7, "role": "button", "label": "Paste", "keys": "Ctrl+V",
      "disabled": false, "selected": false, "checked": false,
      "bounds": [172, 138, 136, 52]
    }
  ]
}
```

## Verify offline

Run [tests/x11-desktop.sh](../tests/x11-desktop.sh) and
[tests/x11-reader.sh](../tests/x11-reader.sh) from the Crude root.
Both use the locked compiler by default with `--checked`. The live
checks need Python 3.8+, Xvfb, libX11 and libXtst. Each starts a private,
authenticated display with TCP disabled. They exercise server keyboard
mapping, XTest input, CLIPBOARD transfers through a separate Xlib client,
pixel readback at four sizes and the independent reader's privacy defaults.
Set `XVFB` to the server path if needed. On Linux x64, set
`QEMU_AARCH64` to also run the ARM64 executables under user emulation.
`tests/x11-desktop.sh --headless` runs only the deterministic checks,
including every Unicode scalar and the PNG preview.

The optional [font generator](../tests/x11_glyphs.py) accepts the same
two Fira Sans files and hashes as [hd_font.py](../tools/hd_font.py).
See the [font license](hd-LICENSE.txt). The [key table generator](../tests/x11_keys.py)
uses Python Unicode normalization and libxkbcommon to emit the final
data section of `x11_text.oil`. Normal builds use the checked-in tables.
