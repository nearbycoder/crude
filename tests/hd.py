"""Check native resolution, downsampling, and translated embedded input."""
import json
from pathlib import Path
import subprocess
import sys

host = [sys.argv[1]]
targets = [host] + ([sys.argv[2:]] if sys.argv[2:] else [])
names = Path("examples/highres.txt").read_text().splitlines()
assert len(names) == len(set(names)) and set(names) <= set(Path("examples/scenes.txt").read_text().split())


def run(target, *commands):
    return subprocess.check_output([*target, *map(str, commands)], timeout=30)


def compare(scene, events):
    # The shell uses a 496x368 viewport. Map each sample back to the
    # top-left source pixel of its 2x2 footprint.
    local, shell = [], ["gallery", *scene]
    for kind, x, y in events:
        local.extend((kind, 2*x, 2*y))
        shell.extend((kind, 272+x, 88+y))
    expected = json.loads(run(host, "tree", scene, *local))
    assert expected != json.loads(run(host, "tree", scene))
    for target in targets:
        group = json.loads(run(target, "tree", *shell))["children"][-1]
        assert group["scale"] == .5 and group["children"] == [expected], scene


compare("store", [("tap", 324, 188)])
compare("analytics", [("move", 225, 210)])
compare("planner", [("grab", 260, 155), ("move", 350, 260), ("release", 350, 260)])
for target in targets:
    pixels = run(target, "rgb", "store")
    assert len(pixels) == 992 * 736 * 3
    frame = run(target, "rgb", "gallery", *"store")
    for y in range(368):
        start = ((88+y)*800 + 272)*3
        a = y * 2 * 992 * 3
        b = a + 992 * 3
        for channel in range(3):
            expected = bytes((pixels[p] + pixels[p+3] + pixels[p+2976] + pixels[p+2979] + 2)//4
                             for p in range(a + channel, b, 6))
            assert frame[start + channel:start + 496*3:3] == expected, (y, channel)
    for restored in ("button", "store"):
        assert run(target, "rgb", "gallery", *"store", "home", *restored) == run(target, "rgb", "gallery", *restored)
print("Verified HiDPI preview pixels, scene switches, taps, hover and drag on", len(targets), "target(s)")

# Check the packed frame after a full replay in every scene. The ten
# full-size scenes must not be scaled again. Input stays in logical pixels.
scenes = Path("examples/scenes.txt").read_text().splitlines()
for name in scenes:
    replay = Path(f"tests/{name}.replay").read_text().split()
    pixels = run(host, "rgb2x", name, *replay)
    assert len(pixels) == 992 * 736 * 3, name
    if name in names:
        assert pixels == run(host, "rgb", name, *replay), name
    for target in targets[1:]:
        assert pixels == run(target, "rgb2x", name, *replay), name

for name in ("button", "store", "transition"):
    pixels = run(host, "rgb2x", name)
    for target in targets:
        shell = run(target, "rgb2x", "gallery", *name)
        assert len(shell) == 1600 * 1024 * 3
        for y in range(736):
            start = ((176 + y) * 1600 + 544) * 3
            row = y * 992 * 3
            assert shell[start:start+992*3] == pixels[row:row+992*3], (name, y)
print("Verified", len(scenes), "full-resolution replays and 1:1 embedded previews on", len(targets), "target(s)")
