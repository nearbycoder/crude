#!/usr/bin/env python3
"""Compile the same scene for both Oil targets and inspect traces and RGB24 snapshots."""

import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
HOST = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}[platform.machine()]
OIL = os.environ.get("OIL", f"../oil/bootstrap/seeds/oil-{HOST}")
QEMU = os.environ.get("QEMU_AARCH64")
LIB = [f"src/{name}.oil" for name in ("surface", "text", "png", "ui", "widgets", "list", "slider", "adaptive")]
LIB.append("examples/adaptive.oil")
REPLAY = (ROOT / "tests/adaptive.replay").read_text().strip()
SNAPSHOTS = {
    "": "a8f9f5df081344be132a7d307f4912eb70ba9e7f1ac8ed35ed7d9e2c751a10a4",
    REPLAY: "62c87fd229ee426c94f7b5895cbe981a1f61ca55195477493c7a19236ea59eed",
    "resize 240 180 3 tab tab tab right": "116b57a483c38b8c5a3894f1c6497aa18f17f239d89e14ee47b1f570479a62db",
    "resize 760 480 2 tab tab tab": "4a4a5c4d69f6b956b7a5f11c44477deb7acf1e7e698f13675f847b7191788041",
    "resize 448 272": "86732f9de723bb457ab6a11f57aa7191b494bf5518c3b1b91e12b8f7f3baff54",
}


def run(command, status=0):
    result = subprocess.run(command, capture_output=True, cwd=ROOT, timeout=30)
    assert result.returncode == status, (command, result.returncode, result.stderr)
    if status:
        assert not result.stdout, (command, result.stdout[:200])
    else:
        assert not result.stderr, result.stderr
    return result.stdout


def build(directory, target, entry, runner):
    output = directory / f"{Path(entry).stem}-{target}"
    run([OIL, "build", *LIB, entry, "-o", output, "--target", target])
    return [*runner, output]


def trace(app):
    events = ("2 tab press tab tab right resize 296 368 pagedown tap 200 200 "
              "resize 240 180 tab end resize 496 368 1 2").split()
    raw = run([*app, "trace", *events])
    frames = [json.loads(line) for line in raw.splitlines()]
    # Each resize, tap or key emits exactly one state after the initial frame.
    # Compare key, offset, monitor, gain and reverb at each step.
    summary = []
    for tree in frames:
        detail = tree["children"][2]
        _, monitor, _, gain, reverb, _ = detail["children"]
        summary.append((tree["focusedKey"], detail["scroll"], monitor["checked"],
                        gain["range"][0], reverb["range"][0]))
    assert summary == [
        (10, 0, True, 65, 15), (11, 0, True, 50, 25), (24, 0, True, 50, 25),
        (24, 0, False, 50, 25), (25, 0, False, 50, 25), (26, 0, False, 50, 25),
        (26, 0, False, 55, 25), (26, 0, False, 55, 25), (26, 72, False, 55, 25),
        (26, 72, False, 75, 25), (26, 117, False, 75, 25), (27, 178, False, 75, 25),
        (27, 178, False, 75, 100), (27, 0, False, 75, 100), (10, 0, True, 65, 15),
        (11, 0, False, 75, 100),
    ], summary
    assert frames[11]["children"][2]["children"][3]["crop"] == [0, 39]
    assert frames[-1] == json.loads(run([*app, "tree", *events]))
    return raw


def resizes(app):
    # Exercise both sides of the stacking, wrapping and dense-mode boundaries.
    sizes = [(240, 180), (270, 239), (272, 240), (296, 368), (307, 368), (308, 368),
             (447, 320), (448, 320), (453, 320), (454, 320), (496, 271), (496, 272),
             (496, 368), (760, 432), (2048, 2016)]
    commands = ["tab", "tab", "tab", "left"]
    for w, h in sizes:
        commands.extend(["resize", str(w), str(h)])
    raw = run([*app, "trace", *commands])
    frames = [json.loads(line) for line in raw.splitlines()[5:]]
    assert len(frames) == len(sizes)
    for (w, h), tree in zip(sizes, frames):
        assert tree["viewport"] == [w, h]
        stacked = w < 448 or h < 272
        assert tree["layout"] == ("stack" if stacked else "split")
        _, nav, pane = tree["children"]
        first, second, third = [item["bounds"] for item in nav["children"]]
        assert all(box[2] and box[3] for box in (first, second, third))
        assert (first[1] == second[1] == third[1]) == stacked
        assert (first[0] == second[0] == third[0]) != stacked
        _, monitor, low_cut, gain, _, _ = pane["children"]
        # Two 126px bases, one 8px gap and two 12px insets.
        assert (monitor["size"][0] == pane["size"][0] - 24) == (pane["size"][0] < 284)
        assert gain["focused"] and gain["range"] == [60, 0, 100, 5]
        assert gain["bounds"][2:] == gain["size"]
        for node in pane["children"]:
            left, top, width, height = node["bounds"]
            x, y, pw, ph = pane["bounds"]
            assert x <= left <= left + width <= x + pw <= w
            assert y <= top <= top + height <= y + ph <= h
            assert all(c + visible <= full for c, visible, full in
                       zip(node["crop"], (width, height), node["size"]))
    return raw


def frames(app):
    outputs = []
    for actions, digest in SNAPSHOTS.items():
        args = actions.split()
        tree = run([*app, "tree", *args])
        assert run([*app, "paint-tree", *args]) == tree
        width, height = json.loads(tree)["viewport"]
        raw = run([*app, "rgb", *args])
        assert len(raw) == width * height * 3
        assert hashlib.sha256(raw).hexdigest() == digest, actions
        png = run([*app, "png", *args])
        assert png.startswith(b"\x89PNG\r\n\x1a\n")
        assert int.from_bytes(png[16:20], "big") == width and int.from_bytes(png[20:24], "big") == height
        outputs.extend([tree, raw, png])
    # The fixed header, input tabs and footer remain identical. Every pixel
    # inside the detail content should translate, including partial glyphs.
    start = run([*app, "rgb", "w"])
    after = run([*app, "rgb", "w", "pagedown"])
    stride = 496 * 3
    assert start[:94 * stride] == after[:94 * stride]
    assert start[339 * stride:] == after[339 * stride:]
    for y in range(94, 339 - 72):
        begin, end = y * stride + 124 * 3, y * stride + 372 * 3
        assert after[begin:end] == start[begin + 72 * stride:end + 72 * stride], y
    return outputs


def check(directory, target, runner):
    tests = build(directory, target, "tests/adaptive.oil", runner)
    run(tests)
    for bad in "workspace capacity duplicate key parent foreign text scale unplaced viewport sealed full".split():
        run([*tests, bad], 2)
    app = build(directory, target, "examples/adaptive_main.oil", runner)
    for bad in ("bogus", "tap 1", "tap 313 116", "resize 0 180", "resize 2049 300",
                "resize 400 2017", "resize -1 50", "resize 320", "w tap 300 339"):
        run([*app, "png", *bad.split()], 2)
    results = [trace(app), resizes(app), *frames(app)]
    print(f"Verified {target} layout, rejected inputs, traces and {len(SNAPSHOTS)} snapshots")
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="adaptive-") as tmp:
        native = check(Path(tmp), HOST, [])
        if HOST == "linux-x64" and QEMU:
            arm = check(Path(tmp), "linux-arm64", [QEMU])
            assert arm == native
            print("Identical x64 and ARM64 trees, traces, RGB24 and PNG output")
