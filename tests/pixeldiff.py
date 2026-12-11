#!/usr/bin/env python3
"""Check the Oil CLI against independent RGB24 arithmetic and real Playback frames."""

import json
import os
from pathlib import Path
import platform
import random
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
LIB = ["src/surface.oil", "src/pixeldiff.oil"]
PLAYBACK = [
    "src/surface.oil", "src/text.oil", "src/png.oil", "src/ui.oil",
    "src/widgets.oil", "src/slider.oil", "src/script.oil",
    "examples/playback.oil", "examples/slider.oil",
]


def run(command, status=0, error=None, stdin=None):
    result = subprocess.run(command, stdin=stdin, capture_output=True, cwd=ROOT, timeout=60)
    assert result.returncode == status, (command, result.returncode, result.stderr)
    if error is not None:
        assert not result.stdout, (command, result.stdout[:300])
        assert result.stderr == (error + "\n").encode(), (command, result.stderr)
    else:
        assert not result.stderr, (command, result.stderr)
    return result.stdout


def reference(w, h, a, b, tolerance):
    assert len(a) == len(b) == w * h * 3
    deltas = bytes(abs(x - y) for x, y in zip(a, b))
    peaks = [max(deltas[i:i + 3]) for i in range(0, len(deltas), 3)]
    outliers = [i for i, peak in enumerate(peaks) if peak > tolerance]
    first = bounds = None
    if outliers:
        xs, ys = zip(*((i % w, i // w) for i in outliers))
        bounds = [min(xs), min(ys), max(xs) + 1, max(ys) + 1]
        at = outliers[0] * 3
        first = dict(x=xs[0], y=ys[0], expected=list(a[at:at + 3]), actual=list(b[at:at + 3]))
    return dict(status="different" if outliers else "match", width=w, height=h,
                tolerance=tolerance, different_pixels=sum(d != 0 for d in peaks),
                outlier_pixels=len(outliers), max_channel=max(peaks), sum_abs=sum(deltas),
                bounds=bounds, first=first)


def compare(tool, w, h, a, b, tolerance=None, known=None):
    args = ["--size", f"{w}x{h}"]
    if tolerance is not None:
        args += ["--tolerance", str(tolerance)]
    if known is None:
        known = reference(w, h, a.read_bytes(), b.read_bytes(), tolerance or 0)
    raw = run([*tool, *args, a, b], int(known["outlier_pixels"] != 0))
    assert raw.endswith(b"\n") and raw.count(b"\n") == 1
    assert json.loads(raw) == known, (args, raw, known)
    return known


def check_frames(tool, api, a, b):
    a.write_bytes(bytes(3))
    b.write_bytes(bytes([255, 0, 1]))
    reports = run([*api, a, b]).splitlines()
    assert [json.loads(line) for line in reports] == [
        compare(tool, 1, 1, a, b, 254), compare(tool, 1, 1, b, b)
    ]
    for kind, base in [("small", 4190208), ("overflow", 2**64 - 1)]:
        run([*api, a, b, kind], 2, f"not enough pixeldiff workspace at cell {base}")

    # Linux packet-mode pipes force two successful reads for a single pixel.
    data = b.read_bytes()
    for split in (1, 2):
        reader, writer = os.pipe2(os.O_DIRECT)
        with os.fdopen(reader, "rb") as source:
            with os.fdopen(writer, "wb", buffering=0) as sink:
                sink.write(data[:split])
                sink.write(data[split:])
            raw = run([*tool, "--size", "1x1", "/dev/stdin", b], stdin=source)
            assert json.loads(raw) == reference(1, 1, data, data, 0)

    # A tolerated change precedes the first outlier. Its x differs from the
    # left edge. Exercise both signs, each channel and a multi-channel change.
    a.write_bytes(bytes([128, 128, 128]) * 12)
    changed = bytearray(a.read_bytes())
    changed[0:3] = bytes([126, 130, 130])
    changed[9:12] = bytes([128, 125, 128])
    changed[15:18] = bytes([128, 128, 131])
    changed[30:33] = bytes([0, 255, 255])
    b.write_bytes(changed)
    result = compare(tool, 4, 3, a, b, 2)
    assert result["different_pixels"] == 4 and result["outlier_pixels"] == 3
    assert result["bounds"] == [1, 0, 4, 3] and result["first"]["x"] == 3
    for tolerance in (None, 0, 3, 128, 255):
        compare(tool, 4, 3, b, a, tolerance)

    # Exact block boundary, short final block and blocks crossing scan lines.
    rng = random.Random(1729)
    for w, h in [(1, 2016), (1359, 1), (1360, 1), (1361, 1), (131, 79)]:
        a.write_bytes(rng.randbytes(w * h * 3))
        b.write_bytes(rng.randbytes(w * h * 3))
        for tolerance in (2, 128, 251):
            compare(tool, w, h, a, b, tolerance)

    # Fill the very last workspace cell. The total error exceeds signed 32 bits.
    w, h = 2048, 2016
    n = w * h
    a.write_bytes(bytes(3 * n))
    b.write_bytes(b"\xff" * (3 * n))
    compare(tool, w, h, a, b, known=dict(
        status="different", width=w, height=h, tolerance=0,
        different_pixels=n, outlier_pixels=n, max_channel=255, sum_abs=n * 3 * 255,
        bounds=[0, 0, w, h], first=dict(x=0, y=0, expected=[0] * 3, actual=[255] * 3)))


def check_errors(tool, a, b):
    assert b"--tolerance" in run([*tool, "--help"])
    run(tool, 2, "usage: pixeldiff --size WIDTHxHEIGHT [--tolerance N] EXPECTED.rgb ACTUAL.rgb, argument count 0")
    for args, error in [
        (["--bad", "1x1"], "expected --size at argument 1"),
        (["--size", "1x1", "--bad", "0"], "expected --tolerance at argument 3"),
        (["--size", "1X1"], "expected WIDTHxHEIGHT, missing x before byte 3"),
        (["--size", "1x1x1"], "invalid width at size byte 1"),
        (["--size", "1x-1"], "invalid height at size byte 2"),
        (["--size", "0x1"], "expected width 1..2048, got 0"),
        (["--size", "1x0"], "expected height 1..2016, got 0"),
        (["--size", "2049x1"], "expected width 1..2048, got 2049"),
        (["--size", "1x2017"], "expected height 1..2016, got 2017"),
        (["--size", "1x1", "--tolerance", "-1"], "invalid tolerance at byte 0"),
        (["--size", "1x1", "--tolerance", "2.5"], "invalid tolerance at byte 1"),
        (["--size", "1x1", "--tolerance", "256"], "expected tolerance 0..255, got 256"),
    ]:
        run([*tool, *args, a, b], 2, error)
    run([*tool, "--size", "1x1", "", b], 2, "expected a frame path at argument 3")

    # Even a mismatch in the first block must not produce a report if the
    # final byte is missing or there is extra data.
    size = 1361 * 3
    a.write_bytes(bytes(size))
    for role in ("expected", "actual"):
        def reject(path, message):
            paths = [path, a] if role == "expected" else [a, path]
            run([*tool, "--size", "1361x1", *paths], 2, f"{role} frame {message}")

        reject(a.with_suffix(".missing"), "open failed, errno 2")
        reject(a.parent, "read failed, errno 21")
        for length in (0, 1, 2, 4079, 4080, 4081, 4082):
            b.write_bytes(b"\x01" * length)
            reject(b, f"truncated at byte {length}")
        b.write_bytes(b"\x01" * (size + 1))
        reject(b, f"has trailing data at byte {size}")


def check_playback(tool, slider, a, b):
    a.write_bytes(run([*slider, "--rgb", "-"]))
    b.write_bytes(run([*slider, "--script", "examples/playback.json", "--at", "0.2", "--rgb", "-"]))
    mid = compare(tool, 496, 368, a, b, 2)
    assert mid["outlier_pixels"] == 765 and mid["bounds"] == [137, 99, 436, 139]
    a.write_bytes(run([*slider, "rgb", "grab", "148", "126", "move", "178", "126"]))
    assert compare(tool, 496, 368, a, b)["different_pixels"] == 0


def verify(directory, target, compiler, runner):
    def build(name, sources):
        binary = directory / f"pixeldiff-{name}-{target}"
        run([*compiler, "build", *sources, "-o", binary, "--target", target])
        return [*runner, binary]

    tool = build("cli", [*LIB, "examples/pixeldiff.oil"])
    api = build("api", [*LIB, "tests/pixeldiff.oil"])
    slider = build("slider", PLAYBACK)
    a = directory / "pixeldiff expected.rgb"
    b = directory / "pixeldiff actual.rgb"
    check_frames(tool, api, a, b)
    check_errors(tool, a, b)
    check_playback(tool, slider, a, b)
    print(f"Verified {target} RGB24 pixel reports, exit codes, input errors and Playback replay")


if __name__ == "__main__":
    host = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}[platform.machine()]
    oil = os.environ.get("OIL", ROOT.parent / "oil/bootstrap/seeds" / f"oil-{host}")
    with tempfile.TemporaryDirectory(prefix="pixeldiff.", dir=ROOT / "tests") as temp:
        verify(Path(temp), host, [oil], [])
        qemu = os.environ.get("QEMU_AARCH64")
        if host == "linux-x64" and qemu:
            arm = Path(oil).with_name("oil-linux-arm64")
            compiler = [qemu, arm] if arm.is_file() else [oil]
            verify(Path(temp), "linux-arm64", compiler, [qemu])
