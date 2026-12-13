"""Exercise the native Scratchpad from an independent Xlib/XTest client."""
import ctypes as c
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import select
import subprocess
import sys
import tempfile
import time


@contextmanager
def process(args, **kwargs):
    proc = subprocess.Popen(args, **kwargs)
    try:
        yield proc
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


@contextmanager
def private_display():
    with tempfile.TemporaryDirectory() as folder:
        cookie = secrets.token_bytes(16)
        auth = Path(folder) / "auth"
        auth.write_bytes(b"\xff\xff\0\0\0\0\0\x12MIT-MAGIC-COOKIE-1\0\x10" + cookie)
        # Never open the user's display or apply a keymap there.
        with (Path(folder) / "xvfb.log").open("w+b") as log, \
             process([os.getenv("XVFB", "Xvfb"), "-displayfd", "1", "-screen", "0",
                      "1920x1080x24", "-noreset", "-nolisten", "tcp", "-auth", auth],
                     stdout=subprocess.PIPE, stderr=log) as server:
            assert select.select([server.stdout], [], [], 10)[0], "Xvfb did not start"
            number = server.stdout.readline().strip()
            if not number.isdigit() or server.poll() is not None:
                log.seek(0)
                raise RuntimeError(log.read().decode(errors="replace"))
            os.environ["XAUTHORITY"] = str(auth)
            os.environ["DISPLAY"] = ":" + number.decode()
            yield "/tmp/.X11-unix/X" + number.decode(), cookie.hex().encode()


P, I, L, U, W = c.c_void_p, c.c_int, c.c_long, c.c_uint, c.c_ulong
common = [("type", I), ("serial", W), ("send", I), ("display", P)]
selection = [(name, W) for name in ("requestor", "selection", "target", "property", "time")]


class Request(c.Structure):
    _fields_ = common + [("owner", W)] + selection


class Notify(c.Structure):
    _fields_ = common + selection


class Event(c.Union):
    _fields_ = [("request", Request), ("notify", Notify), ("data", L * 24)]


class Image(c.Structure):
    _fields_ = [("w", I), ("h", I), ("offset", I), ("format", I), ("data", P),
                ("order", I), ("unit", I), ("bits", I), ("pad", I), ("depth", I),
                ("stride", I), ("bpp", I)]


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = result
    return fn


X = c.CDLL("libX11.so.6")
T = c.CDLL("libXtst.so.6")
bind(X, "XOpenDisplay", P, c.c_char_p)
bind(X, "XDefaultRootWindow", W, P)
bind(X, "XCloseDisplay", I, P)
bind(X, "XQueryTree", I, P, W, P, P, P, P)
bind(X, "XInternAtom", W, P, c.c_char_p, I)
bind(X, "XKeysymToKeycode", c.c_ubyte, P, W)
bind(X, "XChangeKeyboardMapping", I, P, I, I, P, I)
bind(X, "XSetInputFocus", I, P, W, I, W)
bind(X, "XResizeWindow", I, P, W, U, U)
bind(X, "XClearArea", I, P, W, I, I, U, U, I)
bind(X, "XCreateSimpleWindow", W, P, W, I, I, U, U, U, W, W)
bind(X, "XGetWindowProperty", I, P, W, W, L, L, I, W, P, P, P, P, P)
bind(X, "XChangeProperty", I, P, W, W, W, I, I, P, I)
bind(X, "XGetSelectionOwner", W, P, W)
bind(X, "XSetSelectionOwner", I, P, W, W, W)
bind(X, "XConvertSelection", I, P, W, W, W, W, W)
bind(X, "XSendEvent", I, P, W, I, L, P)
bind(X, "XCheckTypedEvent", I, P, I, P)
bind(X, "XGetImage", c.POINTER(Image), P, W, I, I, U, U, W, I)
bind(X, "XDestroyImage", I, P)
bind(X, "XSync", I, P, I)
bind(X, "XFree", I, P)
bind(T, "XTestFakeKeyEvent", I, P, U, I, W)
bind(T, "XTestFakeButtonEvent", I, P, U, I, W)
bind(T, "XTestFakeMotionEvent", I, P, I, I, I, W)


def atom(name):
    return X.XInternAtom(display, name.encode(), 0)


def sync():
    X.XSync(display, 0)


def wait(check, message):
    deadline = time.monotonic() + 8
    while app.poll() is None:
        result = check()
        if result:
            return result
        if time.monotonic() > deadline:
            raise RuntimeError(message)
        time.sleep(0.015)
    raise RuntimeError(("Scratchpad exited", app.returncode, message))


def find_window():
    root_id, parent, children, count = W(), W(), c.POINTER(W)(), U()
    assert X.XQueryTree(display, root, c.byref(root_id), c.byref(parent),
                        c.byref(children), c.byref(count))
    try:
        assert count.value <= 1, "unexpected client on private display"
        return children[0] if count.value else 0
    finally:
        X.XFree(children)


def read_property(w, key, delete=False):
    typ, fmt, size, after, data = W(), I(), W(), W(), P()
    assert not X.XGetWindowProperty(display, w, key, 0, 16384, delete, 0, c.byref(typ),
                                    c.byref(fmt), c.byref(size), c.byref(after), c.byref(data))
    try:
        assert after.value == 0
        if not typ.value:
            return None
        if fmt.value == 32:
            return typ.value, c.cast(data, c.POINTER(W))[:size.value]
        assert fmt.value == 8
        return typ.value, c.string_at(data, size.value)
    finally:
        X.XFree(data)


def tree():
    document = read_property(window, semantics)
    if not document:
        return {}
    assert document[0] == utf8
    return json.loads(document[1])


def control(i):
    return tree()["controls"][i - 1]


def text(value):
    wait(lambda: control(1)["value"] == value, "unexpected scratchpad value")


def status(label):
    wait(lambda: control(5)["label"].startswith(label), f"expected status {label}")


def key(symbol, *modifiers, raw=False):
    def press(code, down):
        assert code and T.XTestFakeKeyEvent(display, code, down, 0)
    keys = [X.XKeysymToKeycode(display, mod) for mod in modifiers]
    code = symbol if raw else X.XKeysymToKeycode(display, ord(symbol) if isinstance(symbol, str) else symbol)
    for mod in keys:
        press(mod, True)
    press(code, True)
    press(code, False)
    for mod in reversed(keys):
        press(mod, False)
    sync()


def click(x, y):
    assert T.XTestFakeMotionEvent(display, 0, x, y, 0)
    for down in (True, False):
        assert T.XTestFakeButtonEvent(display, 1, down, 0)
    sync()


def remap(code, a, b):
    X.XChangeKeyboardMapping(display, code, 2, (W * 2)(a, b), 1)
    sync()


def event(kind):
    result = Event()
    wait(lambda: X.XCheckTypedEvent(display, kind, c.byref(result)), f"missing X11 event {kind}")
    return result


def read_clipboard(target, prop=None):
    if prop is None:
        prop = transfer
    X.XConvertSelection(display, clipboard, target, prop, peer, 0)
    sync()
    notify = event(31).notify
    assert notify.requestor == peer and notify.selection == clipboard and notify.target == target
    if not notify.property:
        return None
    assert notify.property == (prop or target)
    return read_property(peer, notify.property, True)


def deliver(request, value, typ=None):
    assert request.owner == peer and request.requestor == window and request.selection == clipboard
    result = Event()
    result.notify = Notify(31, 0, 1, display, window, clipboard, request.target, 0, request.time)
    if value is not None:
        X.XChangeProperty(display, window, request.property, typ or request.target, 8, 0, value, len(value))
        result.notify.property = request.property
    assert X.XSendEvent(display, window, 0, 0, c.byref(result))
    sync()


def pixels(width, height):
    ptr = X.XGetImage(display, window, 0, 0, width, height, 0xffffffff, 2)
    try:
        image = ptr.contents
        assert image.bpp == 32 and image.stride == 4 * width and image.order == 0
        bgra = c.string_at(image.data, image.stride * height)
        rgb = bytearray(3 * width * height)
        for i in range(3):
            rgb[i::3] = bgra[2-i::4]
        return bytes(rgb)
    finally:
        X.XDestroyImage(ptr)

CTRL, SHIFT, TAB, ESC, ENTER, BACK = 0xffe3, 0xffe1, 0xff09, 0xff1b, 0xff0d, 0xff08


def keyboard():
    start = wait(tree, "initial semantics")
    assert start["version"] == 1 and start["title"] == "Crude Scratchpad" and start["focus"] == 1
    assert control(1) == dict(id=1, role="textbox", label="Scratchpad", keys="Ctrl+Shift+U",
                              disabled=False, selected=False, checked=False,
                              bounds=[24, 68, 432, 54], value="")
    assert control(2)["disabled"] and control(4)["disabled"]
    assert read_property(window, atom("_NET_WM_NAME")) == (utf8, b"Crude Scratchpad")
    assert pixels(480, 248) == reference
    key(TAB)
    wait(lambda: tree()["focus"] == 3, "Tab skips disabled Copy")
    key(TAB, SHIFT)
    wait(lambda: tree()["focus"] == 1, "Shift+Tab returns to the field")
    for code in (200, 201, 204, 205):
        key(code, raw=True)
    text("é雪λя")
    key(202, raw=True)
    key("e")
    key(203, raw=True)
    key("a")
    key("e")
    text("é雪λяéæ")
    key(202, raw=True)
    key(ESC)
    key("e", SHIFT)
    text("é雪λяéæE")
    key("u", CTRL, SHIFT)
    for digit in "1f310":
        key(digit)
    key(ENTER)
    text("é雪λяéæE🌐")
    key(BACK)
    text("é雪λяéæE")
    key("l", CTRL)
    text("")
    # XChangeKeyboardMapping must also update an already-running client.
    remap(201, 0x010003a9, 0x010003a9)
    key(TAB)
    wait(lambda: tree()["focus"] == 3, "keyboard change")
    key(TAB, SHIFT)
    wait(lambda: tree()["focus"] == 1, "keyboard change acknowledgement")
    key(201, raw=True)
    text("Ω")
    key("l", CTRL)
    text("")


def transfers():
    for letter in "caf":
        key(letter)
    key(200, raw=True)
    text("café")
    key("c", CTRL)
    wait(lambda: X.XGetSelectionOwner(display, clipboard) == window, "CLIPBOARD ownership")
    targets = read_clipboard(atom("TARGETS"))
    assert targets[0] == 4 and {utf8, 31, atom("TIMESTAMP")} <= set(targets[1])
    assert read_clipboard(utf8) == (utf8, "café".encode())
    assert read_clipboard(31) == (31, b"caf\xe9")
    assert read_clipboard(utf8, 0) == (utf8, "café".encode())
    assert read_clipboard(atom("image/png")) is None
    assert read_clipboard(atom("TIMESTAMP"))[1][0] != 0
    key("l", CTRL)
    text("")
    # Edit the source, then request our own previous clipboard snapshot.
    key("v", CTRL)
    text("café")
    key("l", CTRL)
    text("")
    X.XSetSelectionOwner(display, clipboard, peer, 0)
    sync()
    assert X.XGetSelectionOwner(display, clipboard) == peer
    key("v", CTRL)
    pending = event(30).request
    assert pending.target == utf8
    # A delayed owner must not block typing or overwrite a later edit.
    key("x")
    text("x")
    deliver(pending, b"late")
    key("l", CTRL)
    text("")
    key("v", CTRL)
    value = 'naïve "λ" \\ 🌐'
    deliver(event(30).request, value.encode())
    text(value)
    key("c", CTRL)
    wait(lambda: X.XGetSelectionOwner(display, clipboard) == window, "reclaim selection")
    assert read_clipboard(utf8) == (utf8, value.encode())
    assert 31 not in read_clipboard(atom("TARGETS"))[1]
    assert read_clipboard(31) is None
    key("l", CTRL)
    text("")
    X.XSetSelectionOwner(display, clipboard, peer, 0)
    sync()
    key("v", CTRL)
    deliver(event(30).request, None)
    fallback = event(30).request
    assert fallback.target == 31
    deliver(fallback, b"\xa3\xe9")
    text("£é")
    for payload, typ, expected in [
            (b"a\nb", utf8, "Single line"), (b"\xed\xa0\x80", utf8, "Paste refused"),
            (b"zero\0byte", utf8, "Paste refused"), (b"no", atom("INCR"), "Paste refused"),
            (b"0" * 4097, utf8, "Paste refused")]:
        key("v", CTRL)
        request = event(30).request
        status("Waiting")
        deliver(request, payload, typ)
        status(expected)
        text("£é")
    key("l", CTRL)
    text("")
    key("v", CTRL)
    deliver(event(30).request, b"a" * 4096)
    text("a" * 4096)
    key("c", CTRL)
    wait(lambda: X.XGetSelectionOwner(display, clipboard) == window, "4096-byte ownership")
    assert read_clipboard(utf8) == (utf8, b"a" * 4096)
    key("l", CTRL)
    text("")


def resize():
    for width, height, left, top, w, h in [(1200, 620, 0, 0, 1200, 620),
                                           (740, 310, 70, 0, 600, 310),
                                           (720, 450, 0, 39, 720, 372),
                                           (240, 124, 0, 0, 240, 124)]:
        X.XResizeWindow(display, window, width, height)
        sync()
        wait(lambda: (tree()["width"], tree()["height"]) == (width, height), "ConfigureNotify")
        expected = bytearray(reference[:3] * (width * height))
        for y in range(h):
            source = (y * 248 // h) * 480
            row = 3 * ((top + y) * width + left)
            for x in range(w):
                offset = 3 * (source + x * 480 // w)
                expected[row + 3*x:row + 3*x + 3] = reference[offset:offset + 3]
        assert pixels(width, height) == expected, (width, height, "fitted pixels")
        X.XClearArea(display, window, 0, 0, 0, 0, 1)
        sync()
        wait(lambda: pixels(width, height) == expected, "expose restores fitted pixmap")
        assert control(1)["bounds"] == [left + 24*w//480, top + 68*h//248, 432*w//480,
                                        (122*h+247)//248 - 68*h//248]
        key("a")
        text("a")
        if left or top:
            click(5, 5)
        clear_x, clear_y, _, _ = control(4)["bounds"]
        click(clear_x, clear_y)
        text("")


if __name__ == "__main__":
    command = sys.argv[1:]
    reference = subprocess.check_output([*command, "--rgb"], timeout=15)
    with private_display() as (socket, cookie):
        display = X.XOpenDisplay(os.environ["DISPLAY"].encode())
        assert display
        root = X.XDefaultRootWindow(display)
        clipboard, utf8, transfer, semantics = map(atom, ("CLIPBOARD", "UTF8_STRING", "_TEST_TRANSFER", "_CRUDE_SEMANTICS"))
        try:
            for number, glyph in enumerate((233, 0x010096ea, 0xfe51, 0xff20, 0x07eb, 0x06d1)):
                remap(200 + number, glyph, glyph)
            with process([*command, socket, "--cookie"], stdin=subprocess.PIPE) as app:
                app.stdin.write(cookie)
                app.stdin.close()
                window = wait(find_window, "initial mapping")
                wait(tree, "initial controls")
                peer = X.XCreateSimpleWindow(display, root, 0, 0, 1, 1, 0, 0, 0)
                X.XSetInputFocus(display, window, 2, 0)
                sync()
                keyboard()
                transfers()
                resize()
                key("q", CTRL)
                assert app.wait(5) == 0
        finally:
            X.XCloseDisplay(display)
    print("Verified mapped keyboard, composition, two-way X11 clipboard, focus, semantics and fitted pixels")
