"""Compare gallery drag bounds with the pure Rune d14c951 helpers and check panel routing."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile


def rune_bounds(root):
    source = (root / "crates/rune-kit-core/src/overlays/dialog.rs").read_text()
    helpers = source[source.index("fn finite_or_zero"):source.index("use crate::glyphs::RESIZE_GRIP")]
    # Replay the same header press on the initial, minimum and enlarged panels.
    # All three keep the original top-left, hence different offsets from center.
    rust = helpers + """
fn main() {
    for [w, h] in [[384., 192.], [352., 176.], [404., 222.]] {
        let layer = [0., 0., 496., 368.];
        let bounds = move_bounds_for_size(layer, [w, h], DEFAULT_LAYER_MARGIN).unwrap();
        let (cx, cy) = ((496. - w) / 2., (368. - h) / 2.);
        for (x, y) in [(0,0), (900,0), (0,700), (900,700), (80,48), (160,192),
                       (81,49), (159,191), (120,120), (121,119), (110,142)] {
            let [dx, dy] = bounds.clamp([56. - cx + x as f32 - 120., 88. - cy + y as f32 - 120.]);
            println!("{w} {h} {x} {y} {} {}", cx + dx, cy + dy);
        }
    }
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bounds.rs"
        path.write_text(rust)
        subprocess.run(["rustc", "--edition=2024", "-Adead_code", path, "-o", path.with_suffix("")], check=True)
        return subprocess.check_output([path.with_suffix("")], text=True).splitlines()


def check(command, cases):
    def run(*args, data=None):
        return subprocess.check_output([*command, *map(str, args)], input=data, timeout=20)

    def tree(*steps):
        return json.loads(run("tree", "dialog", *steps))

    for case in cases:
        w, h, x, y, left, top = map(int, case.split())
        setup = ["press", "grab", 432, 272, "release", w + 48, h + 80]
        # Check the return from an overshoot as well as the edge clamps.
        panel = tree(*setup, "grab", 120, 120, "move", 1000, 1000, "release", x, y)["dialog"]
        assert panel["bounds"] == [left, top, w, h] and panel["capture"] is None, case
        assert panel["children"][0]["bounds"] == [left + w - 56, top + 16, 40, 40]

    before = tree("press", "end")
    events = [{"type": "key", "name": "enter"}, {"type": "key", "name": "end"},
              {"type": "down", "x": 432, "y": 272}, {"type": "move", "x": 600, "y": 500},
              {"type": "cancel"}]
    cancelled = run("--scene", "dialog", "--script", "-", "--tree", "-", data=json.dumps(events).encode())
    assert json.loads(cancelled) == before
    assert tree("press", "end", "grab", 120, 120, "move", 0, 0, "escape") == before

    floating = tree("m", "tap", 36, 210)
    assert "modal" not in floating["dialog"] and not floating["dialog"]["dismissOnBackdrop"]
    assert floating["dialog"]["trigger"] == 1 and floating["children"][1]["focused"]
    assert not any(c["inert"] for c in floating["children"])
    assert not any(c["focused"] for c in floating["dialog"]["children"])
    assert all(c["inert"] for c in before["children"]) and before["dialog"]["modal"]

    panel = before["dialog"]
    assert panel["body"]["firstLine"] == 3 and len(panel["description"].splitlines()) == 5
    assert panel["footer"] == {"pinned": True, "bounds": [56, 184, 384, 96]}
    start = run("rgb", "dialog", "press")
    end = run("rgb", "dialog", "press", "grab", 180, 170, "release", 180, 120)
    assert end == run("rgb", "dialog", "press", "end")
    # Scrolling changes actual text pixels, leaving header and footer untouched.
    stride = 496 * 3
    assert start[:148 * stride] == end[:148 * stride]
    assert start[184 * stride:] == end[184 * stride:]
    assert any(start[y * stride + 240:y * stride + 1050] != end[y * stride + 240:y * stride + 1050]
               for y in range(148, 184))


if __name__ == "__main__":
    expected = rune_bounds(Path(sys.argv[1]))
    if len(sys.argv) > 2:
        check([sys.argv[2]], expected)
        if sys.argv[3:]:
            check(sys.argv[3:], expected)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / "gallery"
            subprocess.run(["tools/build-gallery.sh", app], check=True)
            check([app], expected)
    print(f"Verified {len(expected)} Rune movement bounds, cancellation, non-modal focus and scrolling")
