"""Cross-check motion trace rectangles and pixel damage against fresh snapshots."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


APP = sys.argv[1]
ARM = sys.argv[2:]


def run(*cmd, script=b"", status=0):
    p = subprocess.run(cmd, input=script, capture_output=True, timeout=30)
    assert p.returncode == status, (cmd, p.stderr)
    if status:
        assert not p.stdout
    return p.stdout


def difference(before, after, width):
    delta = [i // 3 for i in range(0, len(after), 3) if before[i:i + 3] != after[i:i + 3]]
    if not delta:
        return 0, None
    ys, xs = zip(*(divmod(i, width) for i in delta))
    return len(delta), [min(xs), min(ys), max(xs) + 1, max(ys) + 1]


def check(scene, steps, fps, script=b""):
    base = ["--scene", scene, "--script", "-"] if script else ["--scene", scene]
    args = [*base, "--frames", str(steps), "--fps", str(fps), "--trace", "-"]
    lines = run(APP, *args, script=script)
    if ARM:
        assert run(*ARM, *args, script=script) == lines
    header, *rows = map(json.loads, lines.splitlines())
    assert len(rows) == steps and header["type"] == "header" and header["hz"] == fps
    width, height = header["width"], header["height"]
    assert (width, height) == ((800, 512) if scene == "gallery" else (496, 368))
    before, rects, labels = None, {}, {}
    for i, frame in enumerate(rows):
        t = (i * 1000 + fps // 2) // fps
        assert frame["t"] == t and frame["n"] == 1
        for gone in frame.get("g", []):
            del rects[gone]
            del labels[gone]
        for meta in frame.get("m", []):
            labels[meta["id"]] = meta["nm"]
        for key, x, y, w, h, opacity, radius, flags in frame["e"]:
            assert key in labels and opacity == 1 and radius >= 0 and flags == 0
            rects[key] = [x, y, w, h]
        assert set(rects) == set(labels)
        observed = {labels[key]: rect for key, rect in rects.items()}
        assert frame["scene"] in observed
        view = [*base, "--at", f"{t / 1000:.3f}"]
        if scene == "transition":
            tree = json.loads(run(APP, *view, "--tree", "-", script=script))
            assert observed["station log"] == tree["log"]["bounds"]
        if scene == "motion":
            tree = json.loads(run(APP, *view, "--tree", "-", script=script))
            assert observed["cable car"] == tree["children"][0]["bounds"]
        rgb = run(APP, *view, "--rgb", "-", script=script)
        expected = (width * height, [0, 0, width, height]) if before is None else difference(before, rgb, width)
        assert (frame["changedPixels"], frame["dirtyPx"]) == expected, (scene, t)
        before = rgb
    return rows


check("motion", 5, 3)
check("spring", 4, 10)
check("transition", 8, 10, Path("examples/transition_drag.json").read_bytes())
check("precision", 4, 10, b'[{"type":"drag","x":248,"y":144,"dx":100,"dur":0.3}]')
assert check("button", 2, 60)[1]["dirtyPx"] is None
nav = check("gallery", 3, 2, b'[{"type":"key","name":"Down","t":0.5}]')
assert nav[1]["g"] and nav[1]["scene"] == "checkbox" and nav[2]["e"] == []
with tempfile.TemporaryDirectory() as temp:
    out = Path(temp) / "trace.jsonl"
    run(APP, "--trace", out, "--frames", "3", "--crop", "1,1,2,2", status=2)
    run(APP, "--trace", out, "--frames", "2", "--script", "-", script=b"[] ?", status=2)
    assert not out.exists()
    run(APP, "--scene", "scroll", "--trace", out, "--frames", "2", "--start", "0.5")
    assert json.loads(out.read_text().splitlines()[1])["t"] == 500
print("Verified JSONL trace geometry, scene changes and RGB damage against independent renders")
