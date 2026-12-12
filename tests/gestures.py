"""Cross-check native commands, scripted gestures and intermediate frames."""
import json
import subprocess
import sys

HOST = [sys.argv[1]]
TARGETS = [HOST] + ([sys.argv[2:]] if sys.argv[2:] else [])


def run(target, *args, script=None, reject=False):
    data = json.dumps(script).encode() if script is not None else b""
    cmd = [*target, *map(str, args)]
    result = subprocess.run(cmd, input=data, capture_output=True, timeout=15)
    assert result.returncode == (2 if reject else 0), (cmd, data, result.stderr)
    if reject:
        assert not result.stdout, cmd
    else:
        assert not result.stderr, result.stderr
        return json.loads(result.stdout)


def tree(scene, *keys):
    return run(HOST, "tree", scene, *keys)


def play(target, scene, events, *args, reject=False):
    return run(target, "--scene", scene, "--tree", "-", "--script", "-", *args, script=events, reject=reject)


pos = dict(x=168, y=133)
one = dict(type="key", name="1")
wheel = dict(dx=-16.25, dy=12.5, type="wheel", **pos)
pinch = dict(type="magnify", delta=0.25)
scroll = dict(type="scroll", dy=-100, **pos)
resize = dict(type="resize", dw=-200, dh=12, dur=0.2)
pan = tree("zoompan", 1, "wheel", 168, 133, -16.25, 12.5)
assert pan["children"][0]["pan"] == [-16.25, 12.5]
zoom = tree("zoompan", 1, "magnify", 168, 133, 0.25)
assert zoom["children"][0]["pan"] == [20, 8.25] and zoom["children"][0]["scale"] == 1.25
command = tree("zoompan", 1, "ctrl+wheel", 168, 133, -16.25, 12.5)
assert command != pan

for target in TARGETS:
    assert play(target, "zoompan", [one, wheel]) == pan
    assert play(target, "zoompan", [one, dict(wheel, ctrl=True, alt=True)]) == pan
    for modifier in ("ctrl", "cmd"):
        event = dict(wheel, phase="began", momentum=False, precise=True, notch=False, time=0.2)
        event[modifier] = True
        assert play(target, "zoompan", [one, event]) == command
    move = dict(type="move", **pos)
    assert play(target, "zoompan", [one, move, pinch]) == zoom
    assert play(target, "zoompan", [one, dict(pinch, **pos)]) == zoom
    assert run(target, "denied", "zoompan", "wheel", 168, 133, 3, 4, "magnify", 168, 133, 0.2) == tree("zoompan")
    shell = run(target, "tree", "gallery", *"zoompan", "press", 1, "magnify", 440, 221, 0.25)
    assert shell["children"][-1]["children"] == [zoom]
    for scene, prefix, x, y, pitch in (("scroll", [], 110, 130, 1), ("filetree", [], 110, 130, 32),
                                      ("dialog", ["press"], 180, 170, 16), ("menu", ["f2"], 350, 168, 40),
                                      ("spreadsheet", [], 90, 90, 28)):
        step = ["wheel", x, y, 0, -pitch]
        expected = tree(scene, *prefix, *step)
        assert expected != tree(scene, *prefix), scene
        assert run(target, "tree", scene, *prefix, *(step[:-1] + [-pitch / 4]) * 4) == expected, scene
        assert run(target, "denied", scene, *step) == tree(scene)
    grid = play(target, "spreadsheet", [dict(scroll, dx=-17, dy=-28)])
    assert (grid["scrollX"], grid["topRow"]) == (17, 1)
    for t, offset in (("0.008", 0), ("0.009", 8), ("0.1", 75), ("0.2", 100)):
        result = play(target, "scroll", [scroll], "--at", t)
        assert result["scrollbar"]["value"] == offset and result["focusIndex"] == 0
    assert play(target, "adaptive", [resize], "--at", "0.1")["viewport"] == [396, 374]
    assert play(target, "adaptive", [resize]) == run(target, "--scene", "adaptive", "--size", "296x380", "--tree", "-")
    assert play(target, "adaptive", [resize, dict(resize, t=0.2, dh=-300)])["viewport"] == [240, 180]
    for scene, name, mods, key in (("spreadsheet", "Right", {"alt": True}, "alt+right"),
                                   ("codeedit", "Left", {"ctrl": True, "shift": True}, "ctrl+shift+left"),
                                   ("filetree", "m", {"cmd": True}, "ctrl+m"),
                                   ("menu", "F10", {"shift": True}, "shift+f10")):
        assert play(target, scene, [dict(type="key", name=name, **mods)]) == tree(scene, key)
    for events in ([pinch], [move, {"type": "pointer-leave"}, pinch], [dict(wheel, phase="cancel")],
                   [dict(wheel, ctrl=1)], [dict(wheel, dy=10000)], [dict(wheel, dx=1.2345678)],
                   [dict(wheel, delta=0)], [dict(pinch, x=1)], [dict(wheel, x=10)],
                   [dict(type="down", **pos), wheel], [scroll, dict(wheel, t=0.1)],
                   [dict(scroll, ctrl=True)], [dict(wheel, type="drag")], [resize]):
        play(target, "zoompan", events, reject=True)
    play(target, "adaptive", [dict(resize, x=33, y=44)], reject=True)
    play(target, "zoompan", [dict(wheel, dy=10000, t=1)], "--at", "0", reject=True)
print(f"Verified wheel accumulation, magnification, scroll, resize and modifier replay on {len(TARGETS)} target(s)")
