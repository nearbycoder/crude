"""Only test the reader on a disposable authenticated X server."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import select
import sys
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parent))
import x11_desktop as peer


def start(args):
    proc = stack.enter_context(peer.process(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                           stderr=subprocess.PIPE, bufsize=0))
    proc.stdin.write(cookie)
    proc.stdin.close()
    return proc


def line(proc, expected):
    assert select.select([proc.stdout], [], [], 5)[0], "reader did not announce focus"
    assert proc.stdout.readline() == expected.encode() + b"\n", "unexpected reader line"


def quiet(proc):
    assert not select.select([proc.stdout], [], [], 0.12)[0], "unexpected disclosure or duplicate output"


def publish(value, kind=None):
    data = value if isinstance(value, bytes) else json.dumps(value).encode()
    peer.X.XChangeProperty(peer.display, peer.window, peer.semantics, kind or peer.utf8,
                           8, 0, data, len(data))
    peer.sync()


def run(readers):
    public, opt_in = readers
    first = "Scratchpad, textbox, Ctrl+Shift+U"
    line(public, first)
    line(opt_in, first + ", blank")
    peer.key("a")
    peer.text("a")
    line(opt_in, first + ", a")
    quiet(public)
    peer.key(peer.TAB)
    for proc in readers:
        line(proc, "Copy, button, Ctrl+C")
    peer.X.XResizeWindow(peer.display, peer.window, 600, 310)
    peer.wait(lambda: peer.tree()["width"] == 600, "reader resize")
    for proc in readers:
        quiet(proc)

    # Emulate another publisher and malformed writes on this private display.
    # The default listener must only speak public names, roles and shortcuts.
    item = dict(id=8, role="checkbox", label="Résumé\nready", keys="Ctrl+S",
                disabled=False, selected=False, checked=True, value="aé\n\x1bλ")
    doc = dict(version=1, focus=8, controls=[item])
    publish(doc)
    line(public, "Résumé ready, checkbox, checked, Ctrl+S")
    line(opt_in, "Résumé ready, checkbox, checked, Ctrl+S, aé  λ")
    item["value"] = "only if requested"
    publish(doc)
    line(opt_in, "Résumé ready, checkbox, checked, Ctrl+S, only if requested")
    quiet(public)
    # Invalid, oversized, wrongly typed or ambiguous updates are ignored.
    item["label"] = "ignored"
    for bad in (b'{"version":1,', b"\xff", b" " * 12977,
                dict(doc, focus=8.5), dict(doc, controls=[item, item]), dict(doc, version=2)):
        publish(bad)
        for proc in readers:
            quiet(proc)
    publish(doc, 31)
    for proc in readers:
        quiet(proc)
    doc["focus"] = 0
    publish(doc)
    for proc in readers:
        line(proc, "No control focused")
    peer.key("q", peer.CTRL)
    for proc in [peer.app, *readers]:
        assert proc.wait(timeout=6) == 0 and not proc.stderr.read(), "unclean reader shutdown"


if __name__ == "__main__":
    pad, reader, *runner = sys.argv[1:]
    for invalid in ("0", "-1", "0x", "0xNOPE", "4294967296"):
        result = subprocess.run([*runner, reader, "unused", invalid], capture_output=True, timeout=5)
        assert result.returncode == 2 and not result.stdout and b"window ID" in result.stderr
    with peer.private_display() as (socket, cookie), ExitStack() as stack:
        peer.display = peer.X.XOpenDisplay(os.environ["DISPLAY"].encode())
        assert peer.display
        stack.callback(peer.X.XCloseDisplay, peer.display)
        peer.root = peer.X.XDefaultRootWindow(peer.display)
        peer.semantics = peer.atom("_CRUDE_SEMANTICS")
        peer.utf8 = peer.atom("UTF8_STRING")
        peer.app = start([*runner, pad, socket, "--cookie"])
        peer.window = peer.wait(peer.find_window, "initial mapping")
        peer.wait(peer.tree, "initial document")
        peer.X.XSetInputFocus(peer.display, peer.window, 2, 0)
        peer.sync()
        run([start([*runner, reader, socket, str(peer.window), "--cookie"]),
             start([*runner, reader, socket, hex(peer.window), "--cookie", "--values"])])
    print("Verified focus updates, value opt-in, deduplication, malformed data and window close")
