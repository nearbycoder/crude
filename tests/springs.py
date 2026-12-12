"""Compare the Oil test executable to the pinned, read-only rune-motion checkout."""
import pathlib
import subprocess
import sys
import tempfile

REV = "d14c95174d9eaa414724c7c3fc16035a522790fd"
REFERENCE = r"""
use rune_motion::{Mount, NodeId, NodeSpec, Rect, Scene, Transition, Phase, prop, tokens};

fn main() {
    for reduced in [false, true] {
        let mut scene = Scene::new();
        scene.set_reduced_motion(reduced);
        let (a, b) = (NodeId(1), NodeId(2));
        let rect = |x| Rect::new(x, 0., 100., 40.);
        let fade = NodeSpec::new(rect(0.)).transition(Transition::opacity());
        scene.insert(a, NodeSpec::new(rect(0.)), Mount::Initial);
        scene.insert(b, fade, Mount::Animated);
        scene.set_frame(a, rect(200.), tokens::REFLOW);
        for ms in 0..=1400 {
            let t = ms as f64 / 1000.;
            scene.frame_at(t);
            match ms {
                80 => {
                    scene.set_frame(a, rect(20.), tokens::REFLOW);
                    scene.remove(b);
                }
                155 => {
                    scene.set_frame(a, rect(160.), tokens::REFLOW);
                    scene.insert(b, fade, Mount::Animated);
                }
                1000 => scene.remove(b),
                _ => {}
            }
            if matches!(ms, 80 | 155 | 1000) { scene.frame_at(t); }
            let phase = match scene.phase(b) {
                None => 0, Some(Phase::Entering) => 1, Some(Phase::Present) => 2,
                Some(Phase::Exiting { .. }) => 3,
            };
            let s = scene.store();
            let x = s.get(a, prop::FRAME).unwrap().x;
            let v = s.velocity(a, prop::FRAME).unwrap().x;
            let alpha = scene.presented(b).map_or(0., |p| p.opacity);
            let rate = s.velocity(b, prop::PRESENCE).unwrap_or(0.);
            println!("{phase} {x} {v} {alpha} {rate}");
        }
    }
}
"""


def run(*args):
    return subprocess.check_output(args, text=True).splitlines()


def main(repo, test):
    assert run("git", "-C", repo, "rev-parse", "HEAD") == [REV]
    with tempfile.TemporaryDirectory() as name:
        tmp = pathlib.Path(name)
        lib = tmp / "librune_motion.rlib"
        src = tmp / "compare.rs"
        src.write_text(REFERENCE)
        run("rustc", "--edition=2024", "--crate-type=rlib", "--crate-name=rune_motion",
            pathlib.Path(repo) / "crates/rune-motion/src/lib.rs", "-o", lib)
        run("rustc", "--edition=2024", src, "--extern", f"rune_motion={lib}", "-o", tmp / "run")
        expected = run(tmp / "run")
    actual = run(test, "samples")
    assert len(actual) == len(expected) == 2802
    peak = [0.] * 4
    for i, (row, sample) in enumerate(zip(actual, expected)):
        phase, *raw = map(int, row.split())
        ref_phase, *want = map(float, sample.split())
        assert phase == ref_phase, (i, phase, ref_phase)
        got = [(value - 10**18) / 10**9 for value in raw]
        for j, (v, r) in enumerate(zip(got, want)):
            delta = abs(v - r)
            peak[j] = max(peak[j], delta)
            assert delta <= (0.001, 0.01, 0.00001, 0.001)[j], (i, j, v, r)
    print("2802 samples, all phases match. Max absolute errors (px, px/s, opacity, opacity/s)", *peak)


if __name__ == "__main__":
    main(*sys.argv[1:])
