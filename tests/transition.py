"""Exercise the actual gallery scene, including when its registry entry is pending."""
import argparse
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import tempfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
HOST = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}[platform.machine()]
OIL_HOME = Path(os.environ.get("OIL_HOME", ROOT.parent / "oil")).resolve()
OIL = Path(os.environ.get("OIL", OIL_HOME / "bootstrap/seeds" / ("oil-" + HOST))).resolve()
LIB = ["src/surface.oil", "src/text.oil", "src/png.oil", "src/ui.oil", "src/widgets.oil",
       "src/transition.oil", "examples/transition.oil", "tests/transition.oil"]


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, timeout=60)


def build(temp):
    # Reuse the normal registry generator and host. No checkout edits.
    gallery = ROOT
    manifest = (ROOT / "examples/scenes.txt").read_text()
    if "transition" not in manifest.splitlines():
        gallery = temp
        (temp / "src").symlink_to(ROOT / "src")
        (temp / "tools").symlink_to(ROOT / "tools")
        (temp / "examples").mkdir()
        for f in (ROOT / "examples").glob("*.oil"):
            (temp / "examples" / f.name).symlink_to(f)
        (temp / "examples/scenes.txt").write_text(manifest.rstrip() + "\ntransition\n")
    os.environ.update(OIL=str(OIL), OIL_HOME=str(OIL_HOME))
    targets = [(HOST, [])]
    if HOST == "linux-x64" and os.environ.get("QEMU_AARCH64"):
        targets.append(("linux-arm64", [os.environ["QEMU_AARCH64"]]))
    apps, curves = [], []
    for target, prefix in targets:
        logic, app = temp / ("test-" + target), temp / target
        run(OIL, "build", *LIB, "-o", logic, "--target", target)
        run(*prefix, logic)
        curves.append(run(*prefix, logic, "curve"))
        run(gallery / "tools/build-gallery.sh", app, target)
        apps.append([*prefix, app])
    assert curves[0] == curves[-1]
    if "RUNE_EASING" in os.environ:
        reference = Path(os.environ["RUNE_EASING"]).resolve()
        assert run("git", "hash-object", reference).strip() == b"c7349bf495423185b65e7c4de37a420c20094c1f"
        (temp / "easing.rs").write_bytes(reference.read_bytes())
        driver = temp / "compare.rs"
        driver.write_text('''mod easing;
fn main() {
    for i in 0..=10000 {
        println!("{:.10}", easing::Easing::EASE_IN_OUT.eval(i as f32 / 10000.0));
    }
}
''')
        run("rustc", "--edition", "2024", "-Adead_code", driver, "-o", temp / "rune")
        rune = run(temp / "rune").splitlines()
        oil = curves[0].splitlines()
        assert len(rune) == len(oil) == 10001
        error = max(abs(float(r) * 1_000_000 - int(o)) for r, o in zip(rune, oil))
        assert error < 1
        print(f"10,001 Rune easing samples, max error {error:.4f} millionths")
    return apps


def chunk(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))


def sheet(frames, output):
    # Pack actual RGB24 captures unscaled, three per row, with 4px gutters.
    stride = 496 * 3
    scan = bytearray()
    for top in (0, 3):
        if top:
            scan.extend((b"\0" + b"\x40" * (1496 * 3)) * 4)
        for i in range(0, stride * 368, stride):
            scan.extend(b"\0" + (b"\x40" * 12).join(f[i:i+stride] for f in frames[top:top+3]))
    head = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1496, 740, 8, 2, 0, 0, 0))
    if output:
        with output.open("xb") as f:
            f.write(head + chunk(b"IDAT", zlib.compress(scan, 9)) + chunk(b"IEND", b""))
    else:
        saved = (ROOT / "examples/transition.png").read_bytes()
        assert saved.startswith(head)
        data = saved[len(head)+8:-16]
        assert saved[len(head):] == chunk(b"IDAT", data) + chunk(b"IEND", b"")
        assert zlib.decompress(data) == scan


def verify(apps, output, pointer):
    def gallery(*args):
        results = [run(*app, *args) for app in apps]
        assert results[0] == results[-1], args
        return results[0]

    def sample(ms, mode, script="examples/transition.json"):
        return gallery("--scene", "transition", "--script", script, "--at", f"{ms/1000:.3f}", mode, "-")

    for ms, night, log in [(300, 500000, 0), (450, 870838, 500000), (600, 1000000, 1000000),
                           (720, 1000000, 500000), (795, 1000000, 750000), (870, 1000000, 1000000),
                           (1400, 500000, 0), (1550, 750000, 0), (1700, 1000000, 0)]:
        state = json.loads(sample(ms, "--tree"))
        assert (state["nightMillionths"], state["log"]["presenceMillionths"]) == (night, log), ms
        assert state["log"]["inert"] == (ms in (300, 600) or ms >= 1400), ms
    replay = (ROOT / "tests/transition.replay").read_text().split()
    assert gallery("paint-tree", "transition", *replay) == sample(795, "--tree")
    assert gallery("denied", "transition", *replay) == gallery("tree", "transition")
    start = gallery("rgb", "transition")
    frames = [start] + [sample(t, "--rgb") for t in (300, 450, 600, 720, 795)]
    assert all(len(f) == 496 * 368 * 3 for f in frames)
    assert frames[-1] == gallery("rgb", "transition", *replay)
    assert sample(795, "--snap") == gallery("png", "transition", *replay)

    if pointer:
        drag = "examples/transition_drag.json"
        for ms, value in ((300, 1000000), (400, 750000), (520, 500000), (640, 0)):
            log = json.loads(sample(ms, "--tree", drag))["log"]
            assert log["presenceMillionths"] == value and log["dragging"] == (ms < 520)
            assert log["inert"] == (ms >= 520) and log["mounted"] == (ms < 640)
        assert sample(400, "--rgb", drag) == gallery("rgb", "transition", "press", "at", "300",
                                                    "escape", "at", "420", "press", "at", "495")

    # Independent pixel oracle for the entire sky and for both half-open
    # sheets. The clock readout is outside the crossfaded sky.
    def row(frame, y, left, right):
        return frame[(496*y+left)*3:(496*y+right)*3]

    def half(a, b):
        return bytes((x + y + 1) // 2 for x, y in zip(a, b))

    night = sample(1700, "--rgb")
    opened = gallery("rgb", "transition", "press", "at", "300")
    sliding = gallery("rgb", "transition", "press", "at", "150")
    reduced = gallery("rgb", "transition", "tab", "press", "at", "90")
    assert sliding == gallery("rgb", "transition", "press", "at", "75", "at", "150")
    for y in range(68, 280):
        if y < 233:
            assert row(frames[1], y, 24, 472) == half(row(start, y, 24, 472), row(night, y, 24, 472))
        for frame, x in ((sliding, 356), (reduced, 240)):
            assert row(frame, y, 0, x) == row(start, y, 0, x)
            source_end = 240 + (472 - x)
            assert row(frame, y, x, 472) == half(row(start, y, x, 472), row(opened, y, 240, source_end))
            assert row(frame, y, 472, 496) == row(start, y, 472, 496)
    sheet(frames, output)
    print(f"Verified transition timing, gestures, trees and composited frames on {len(apps)} target(s)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, help="save a new contact sheet instead of comparing the fixture")
    parser.add_argument("--pointer", action="store_true", help="also exercise gallery drag dispatch")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        verify(build(Path(tmp)), args.capture, args.pointer)
