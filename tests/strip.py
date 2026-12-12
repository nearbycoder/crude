"""Compare every tile and gutter with separate, timestamped gallery runs."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib


APP = sys.argv[1]
ARM = sys.argv[2:]


def invoke(*args, script=b"", status=0):
    p = subprocess.run(args, input=script, capture_output=True, timeout=45)
    assert p.returncode == status, (args, p.returncode, p.stderr)
    if status:
        assert not p.stdout
    return p.stdout


def pixels(png):
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    w, h, depth, color = struct.unpack(">IIBB", png[16:26])
    assert (depth, color) == (8, 2)
    offset = 8
    data = bytearray()
    while offset < len(png):
        n, key = struct.unpack_from(">I4s", png, offset)
        payload = png[offset + 8:offset + 8 + n]
        assert zlib.crc32(key + payload) == struct.unpack_from(">I", png, offset + 8 + n)[0]
        if key == b"IDAT":
            data.extend(payload)
        offset += n + 12
    scan = zlib.decompress(data)
    stride = 3 * w + 1
    assert len(scan) == stride * h and not any(scan[::stride])
    return w, h, b"".join(scan[i + 1:i + stride] for i in range(0, len(scan), stride))


def compare(scene, count, *, fps=60, every=1, start=0, columns=10, crop=None, script=b""):
    args = ["--scene", scene]
    if script:
        args += ["--script", "-"]
    capture = ["--strip", "-", "--frames", str(count)]
    if fps != 60:
        capture += ["--fps", str(fps)]
    if every != 1:
        capture += ["--every", str(every)]
    if start:
        capture += ["--start", f"{start / 1000:.3f}"]
    if columns != 10:
        capture += ["--cols", str(columns)]
    if crop is not None:
        capture += ["--crop", ",".join(map(str, crop))]
    frame = invoke(APP, *args, *capture, script=script)
    if ARM:
        assert invoke(*ARM, *args, *capture, script=script) == frame, scene
    w, h, actual = pixels(frame)
    full_w, full_h = (800, 512) if scene == "gallery" else (496, 368)
    x, y, cw, ch = crop or (0, 0, full_w, full_h)
    indices = range(0, count, every)
    columns = min(columns, len(indices))
    rows = (len(indices) + columns - 1) // columns
    assert w == columns * (cw + 4) - 4 and h == rows * (ch + 4) - 4
    expected = bytearray([128]) * (w * h * 3)
    for tile, i in enumerate(indices):
        index = (start * fps + 500) // 1000 + i
        ms = (index * 1000 + fps // 2) // fps
        raw = invoke(APP, *args, "--at", f"{ms / 1000:.3f}", "--rgb", "-", script=script)
        if scene == "adaptive":
            full_w, full_h = struct.unpack(">II", invoke(
                APP, *args, "--at", f"{ms / 1000:.3f}", "--snap", "-", script=script)[16:24])
        assert len(raw) == 3 * full_w * full_h
        left, top = (tile % columns) * (cw + 4), (tile // columns) * (ch + 4)
        for row in range(ch):
            a = 3 * ((row + y) * full_w + x)
            b = 3 * ((row + top) * w + left)
            expected[b:b + cw * 3] = raw[a:a + cw * 3]
    assert actual == expected, scene


compare("motion", 24, every=3, columns=3, start=23, crop=(24, 70, 448, 168),
        script=Path("examples/motion.json").read_bytes())
compare("editor", 7, fps=20, crop=(24, 114, 448, 64),
        script=b'[{"type":"type","text":"River","every":0.05},'
               b'{"t":0.2,"type":"key","name":"Home"},{"t":0.2,"type":"type","text":"H"}]')
compare("precision", 6, fps=10, crop=(24, 96, 448, 72),
        script=b'[{"type":"drag","x":248,"y":144,"dx":100,"dur":0.4}]')
compare("zoompan", 6, fps=20, crop=(24, 56, 448, 220),
        script=b'[{"type":"key","name":"1"},{"type":"scroll","x":130,"y":165,"dx":-120.75,"dy":40}]')
compare("dialog", 9, fps=40, columns=3, crop=(56, 88, 384, 192),
        script=b'[{"type":"key","name":"Enter"},{"type":"scroll","x":180,"y":170,"dy":-30}]')
compare("adaptive", 7, fps=20, columns=4, crop=(0, 0, 290, 325),
        script=b'[{"type":"resize","dw":-200,"dh":-36}]')
compare("gallery", 3, fps=2, columns=1, crop=(272, 88, 496, 368),
        script=b'[{"type":"key","name":"Down","t":0.5},{"x":374,"y":334,"t":1}]')
# This single image occupies more pixels than the original Oil cell space.
compare("progress", 24, columns=6)
assert invoke(APP, "--strip", "-", "--scene", "motion", "--frames", "1") == invoke(APP, "png", "motion")

with tempfile.TemporaryDirectory() as temp:
    out = Path(temp) / "strip.png"
    for bad in ["", "--frames 0", "--frames 10 --cols 0", "--frames 1 --every 0",
                "--frames 2 --crop 0,0,0,1", "--frames 3 --crop 1,2,,4",
                "--frames 4 --crop 2,2,496,368", "--frames 2 --crop 0,0,1,1,2",
                "--frames 1 --at 0", "--frames 2 --fps 1001", "--frames 2 --start 86400",
                "--frames 50 --cols 50", "--frames 1000"]:
        invoke(APP, "--scene", "button", "--strip", out, *bad.split(), status=2)
        assert not out.exists()
    invoke(APP, "--strip", out, "--frames", "2", "--script", "-",
           script=b'[{"type":"key","name":"Down","t":0.01}] trailing', status=2)
    assert not out.exists()
    invoke(APP, "--scene", "progress", "--frames", "5", "--tree", "-", status=2)
    invoke(APP, "--strip", out, "--frames", "2", "--crop", "0,0,12,12")
    saved = out.read_bytes()
    invoke(APP, "--strip", out, "--frames", "2", status=2)
    assert saved == out.read_bytes()
print("Verified timed frame strips, crops, event ordering, bounds and PNG encoding")
