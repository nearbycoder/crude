"""Compare captured input in the window-sized gallery, scripts and the inspector."""
import json
from pathlib import Path
import subprocess
import sys

HOST = [sys.argv[1]]
TARGETS = [HOST] + ([sys.argv[2:]] if sys.argv[2:] else [])
HIGHRES = set(Path("examples/highres.txt").read_text().splitlines())
NAMES = Path("examples/scenes.txt").read_text().splitlines()
# Optional setup keys, press and end coordinates in the local viewport.
GESTURES = {
    "material": ([], 225, 312, 408, 312),
    "dialog": (["press"], 120, 120, 140, 100),
    "filetree": ([], 474, 100, 474, 316),
    "diffview": ([], 100, 100, 350, 152),
    "segmented": ([], 296, 308, 296, 308),
    "toast": ([], 440, 288, 440, 288),
    "dock": ([], 300, 90, 320, 94),
    "spreadsheet": ([], 194, 106, 25, 158),
    "tabstrip": ([], 130, 80, 345, 90),
    "sidebar": ([], 170, 135, 170, 167),
    "sortable": ([], 40, 136, 40, 240),
    "swiperow": ([], 380, 104, 72, 104),
    "sheet": ([], 248, 196, 248, 265),
    "zoompan": (["1"], 160, 140, 240, 170),
    "numberfield": ([], 80, 210, 92, 210),
    "rangepair": ([], 123, 218, 210, 100),
    "picker": ([], 188, 210, 188, 122),
    "richtext": ([], 42, 127, 174, 162),
    "codeedit": ([], 60, 52, 252, 110),
    "nodegraph": ([], 48, 94, 88, 114),
    "timeline": ([], 230, 115, 259, 115),
}


def run(target, *args, data=b""):
    cmd = [*target, *map(str, args)]
    p = subprocess.run(cmd, input=data, capture_output=True, timeout=25)
    assert p.returncode == 0 and not p.stderr, (cmd, p.returncode, p.stderr)
    return json.loads(p.stdout)


def browser(scene):
    pages, rows = divmod(NAMES.index(scene), 10)
    return ["tree", "gallery", *(["pagedown"] * pages), *(["down"] * rows)]


def rpc(target, scene, methods):
    lines = [json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params})
             for i, (method, params) in enumerate(methods)]
    p = subprocess.run([*target, "--scene", scene, "--inspect-socket", "stdin"],
                       input=("\n".join(lines) + "\n").encode(), capture_output=True, timeout=25)
    assert p.returncode == 0 and not p.stderr, (scene, p.stderr)
    rows = [json.loads(line) for line in p.stdout.splitlines()]
    assert len(lines) == len(rows) and all("result" in row for row in rows), (scene, rows)
    return rows[-1]["result"]["tree"]


def gestures():
    for scene, (keys, x, y, u, v) in GESTURES.items():
        scale = 2 if scene in HIGHRES else 1
        preview = ["grab", x + 272, y + 88, "move", u + 272, v + 88, "release", u + 272, v + 88]
        x, y, u, v = (p * scale for p in (x, y, u, v))
        grab = ["grab", x, y, "move", u, v]
        release = ["release", u, v]
        down = {"type": "down", "x": x, "y": y}
        move = {"type": "move", "x": u, "y": v}
        up = {"type": "up", "x": u, "y": v}
        start = [{"type": "key", "name": k} for k in keys]
        script = json.dumps([*start, down, move, up]).encode()
        before = run(HOST, "tree", scene, *keys)
        after = run(HOST, "tree", scene, *keys, *grab, *release)
        cancel = run(HOST, "tree", scene, *keys, *grab, "escape")
        assert before != after, scene
        assert run(HOST, "denied", scene, *grab, *release) == run(HOST, "tree", scene), scene
        for target in TARGETS:
            assert run(target, "--scene", scene, "--tree", "-", "--script", "-", data=script) == after, scene
            # Pressing the preview takes focus even if the sidebar held it.
            init = ["press", *keys] if keys else []
            shell = run(target, *browser(scene), *init, *preview)
            assert not shell["children"][0]["focused"], scene
            assert shell["children"][-1]["children"] == [after], scene
            methods = [("input", {"events": [*start, down, move]}), ("input", {"type": "cancel"}), ("tree", {})]
            assert rpc(target, scene, methods) == cancel, scene


def hover():
    move = {"type": "move", "x": 360, "y": 292}
    leave = {"type": "pointer-leave"}
    steps = ["move", 360, 292, "at", 300]
    opened = run(HOST, "tree", "tooltip", *steps)
    closed = run(HOST, "tree", "tooltip", *steps, "pointer-leave", "at", 500)
    assert opened["children"][2]["expanded"] and not closed["children"][2]["expanded"]
    assert run(HOST, "denied", "tooltip", *steps) == run(HOST, "tree", "tooltip", "at", 300)
    for target in TARGETS:
        script = json.dumps([move, {**leave, "t": 0.3}]).encode()
        assert run(target, "--scene", "tooltip", "--script", "-", "--at", "0.5", "--tree", "-", data=script) == closed
        methods = [("input", move), ("clock", {"advance": 0.3}), ("tree", {})]
        assert rpc(target, "tooltip", methods) == opened
        methods.extend([("input", leave), ("clock", {"advance": 0.2}), ("tree", {})])
        assert rpc(target, "tooltip", methods) == closed
        shell = run(target, *browser("tooltip"), "move", 632, 380, "at", 300, "move", 30, 300, "at", 500)
        assert shell["children"][-1]["children"] == [closed]


def jump():
    for name in NAMES:
        found = run(HOST, "tree", "gallery", *name)
        sidebar = found["children"][0]
        assert sidebar["focused"] and sidebar["query"] == name
        assert [n["label"] for n in sidebar["children"] if n["selected"]] == [name]
    for target in TARGETS:
        last = run(target, "tree", "gallery", "end")
        assert run(target, "tree", "gallery", *NAMES[-1].upper(), "at", 1000) == run(target, "tree", "gallery", "end", "at", 1000)
        assert run(target, "tree", "gallery", *NAMES[-1], "escape") == last
        assert run(target, "tree", "gallery", "s", "s")["children"][0]["query"] == "s"
        assert run(target, "denied", "gallery", *NAMES[-1]) == run(target, "tree", "gallery")
        assert run(target, "tree", "gallery", "k", "e", "at", 999, "backspace")["children"][0]["query"] == "k"
        header = json.dumps([{"type": "type", "text": NAMES[-1]}]).encode()
        by_script = run(target, "--scene", "gallery", "--script", "-", "--tree", "-", data=header)
        assert by_script["children"][0]["query"] == NAMES[-1]
        assert run(target, "tree", "gallery", *NAMES[-1], "press") == run(target, "tree", "gallery", "end", "press")


gestures()
hover()
jump()
print(f"Verified {len(GESTURES)} pointer routes, capture, cancellation, hover and {len(NAMES)} scene names")
