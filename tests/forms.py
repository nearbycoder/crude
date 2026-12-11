"""Exercise the Oil gallery executable built by forms.sh."""
import json
from pathlib import Path
import subprocess
import sys


directory = Path(sys.argv[1])
program = sys.argv[2:]
replay = Path("tests/forms.replay").read_text().split()
script = ["--scene", "forms", "--script", "examples/forms.json"]


def run(*args):
    return subprocess.check_output([*program, *args])


def scene(*events):
    return json.loads(run("tree", "forms", *events))


def snapshot(time):
    return run(*script, "--at", time, "--a11y", "-")


def focused(tree):
    def walk(node):
        if "focused" in node.get("states", []):
            yield node["key"]
        for child in node.get("children", []):
            yield from walk(child)
    keys = list(walk(tree))
    assert len(keys) == 1, keys
    return keys[0]


def verify_error(group, message):
    field, error = group["children"]
    assert "description" not in group
    assert "invalid" in field["states"]
    assert field["description"] == message
    assert error == {"role": "label", "key": "error", "name": message,
                     "states": ["live-assertive"]}


def pixel(frame, x, y):
    start = (y * 496 + x) * 3
    return tuple(frame[start:start + 3])


initial = scene()
assert initial["role"] == "form" and focused(initial) == "team"
assert initial["committed"] == {"team": "Cedar", "seats": 6, "invite": False}
assert run("denied", "forms", *replay) == run("tree", "forms")
assert run("paint-tree", "forms", *replay) == run("tree", "forms", *replay)
assert run("a11y", "forms", *replay) == run("tree", "forms", *replay)
assert scene("back", "press") == initial
assert scene("tap", "420", "205", "escape") == initial

# An invalid local submit must expose every error without starting a check.
invalid = ["ctrl+a", "delete", "tab", "ctrl+a", "0", "tap", "100", "288"]
bad = scene(*invalid)
assert focused(bad) == "team" and bad["generation"] == bad["pending"] == 0
assert bad["committed"] == initial["committed"]
verify_error(bad["children"][0], "Team name is required")
verify_error(bad["children"][1], "Choose 1 to 24 seats")
assert bad["children"][1]["children"][0]["range"] == [None, 1, 24, 1]
one_error = scene(*invalid, "S", "k", "y", "enter")
assert focused(one_error) == "seats"
assert one_error["children"][0]["description"] == "3 to 18 characters"
assert len(one_error["children"][0]["children"]) == 1
assert scene(*invalid, "escape") == initial

# The stepper shares the integer draft with the editor and respects limits.
assert scene("tab", "up") == scene("tap", "451", "110")
assert scene("tab", "down") == scene("tap", "320", "110")
steps = ["tab", "ctrl+a", "5"]
for key, expected in [("up", 6), ("pageup", 11), ("pagedown", 6), ("down", 5)]:
    steps.append(key)
    spin = scene(*steps)["children"][1]["children"][0]
    assert spin["role"] == "spin-button" and spin["range"] == [expected, 1, 24, 1]
for text, key in [("1", "down"), ("24", "up")]:
    tree = scene("tab", "ctrl+a", *text, key)
    assert tree["children"][1]["children"][0]["range"] == [int(text), 1, 24, 1]
assert scene("home", "delete", "C", "end", "left", "right") == initial
escaped = scene("ctrl+a", "A", '"', "\\", "space", "Z", "enter", "at", "400")
assert escaped["committed"]["team"] == 'A"\\ Z'

# Orbit fails remotely. Its error replaces help at the same coordinates.
assert scene(*replay[:-1], "399")["pending"] == 1
taken = scene(*replay)
assert focused(taken) == "team" and taken["saves"] == taken["pending"] == 0
assert taken["committed"] == initial["committed"]
verify_error(taken["children"][0], "Name is taken")
assert taken["children"][0]["children"][0]["bounds"] == initial["children"][0]["children"][0]["bounds"]
assert scene(*replay, "tab", "back") == taken
assert scene(*replay, "tap", "250", "280") == initial

# Timed replay submits Orbit and then Sky. The first rejection arrives
# at 500 ms, the valid replacement at 760 ms. No partial commit is visible.
assert snapshot("0.499") == snapshot("0.5") == snapshot("0.759")
pending = json.loads(snapshot("0.5"))
assert pending["pending"] == 1 and pending["committed"] == initial["committed"]
assert pending["children"][0]["children"][0]["value"] == "Sky"
assert pending["children"][-1]["name"] == "Checking"
assert focused(pending) == "save" and pending["dirty"]
saved = json.loads(snapshot("0.76"))
assert saved["committed"] == {"team": "Sky", "seats": 7, "invite": True}
assert saved["saves"] == 1 and not saved["dirty"] and saved["pending"] == 0
assert snapshot("0.76") == snapshot("5")
positive = ["ctrl+a", "S", "k", "y", "tab", "up", "tab", "press", "tab", "enter", "at", "400"]
assert scene(*positive) == saved
reset = scene(*positive, "tap", "400", "280")
assert reset["dirty"] and reset["committed"] == saved["committed"]
assert reset["children"][:-1] == initial["children"][:-1]
assert reset["children"][-1]["name"] == "Unsaved"
restored = scene(*positive, "tap", "400", "280", "escape")
assert restored["committed"] == saved["committed"] and not restored["dirty"]
assert restored["children"][0]["children"][0]["value"] == "Sky"
for cancel in [["escape"], ["tap", "400", "280"]]:
    assert scene("X", "enter", *cancel, "at", "400") == initial

for args in [["tap", "300", "110"], ["tap", "472", "100"], ["unknown"],
             ["tab", "tab", "A"], ["ctrl+a", *(["z"] * 20)], ["tab", "ctrl+a", *"123456"]]:
    result = subprocess.run([*program, "tree", "forms", *args], capture_output=True)
    assert result.returncode == 2 and not result.stdout, args

for name, events in [("initial", []), ("invalid", invalid), ("taken", replay), ("saved", positive)]:
    frame = run("rgb", "forms", *events)
    assert len(frame) == 496 * 368 * 3
    if name in ("invalid", "taken"):
        assert pixel(frame, 80, 84) == (255, 125, 109)
        assert pixel(frame, 80, 80) == (255, 189, 76)
        assert any(pixel(frame, x, 148) == (255, 125, 109) for x in range(25, 230))
    if name == "initial":
        assert pixel(frame, 80, 84) == (255, 189, 76)
    if name == "saved":
        assert frame == run(*script, "--at", "0.76", "--rgb", "-")
    (directory / f"forms_{name}.rgb").write_bytes(frame)
    (directory / f"forms_{name}.json").write_bytes(run("tree", "forms", *events))
(directory / "forms_pending.json").write_bytes(snapshot("0.5"))
(directory / "forms_saved.png").write_bytes(run(*script, "--at", "0.76", "--snap", "-"))
