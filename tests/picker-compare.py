"""Optional differential test. Pass the root of a Rune d14c951 checkout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
wheel = Path(sys.argv[1]).resolve() / "crates/rune-kit-core/src/wheel_picker"
# Compile the reference's pure functions and state methods without Rune's
# window/event dependencies. Only the unused row-look and item types need stubs.
state = (wheel / "state.rs").read_text()
methods = (state[state.index("use super::WheelOption"):state.index("    /// Processes a mouse")]
           + state[state.index("    pub fn step_motion"):state.index("    /// Advances active momentum")]
           + "}\n")
rust = """
#![allow(dead_code, unused_imports)]
struct RowLook { distance:f32, abs_distance:f32, normalized:f32, selected:bool,
    disabled:bool, opacity:f32, scale:f32, vertical_scale:f32 }
struct WheelOption<T> { value:T, disabled:bool }
mod math;
mod state;
fn main() {
    for looping in [false, true] {
        for q in -16..=64 {
            let i = math::snap_nearest_index(q as f64 / 4., 12, looping, |i| i == 2 || i == 4);
            println!("{}", i.unwrap());
        }
        for start in [0, 1, 3, 5, 6, 7, 8, 9, 10, 11] {
            for delta in [-5, -1, 1, 5] {
                println!("{}", math::step_enabled_index(Some(start), delta, 12, looping,
                    |i| i == 2 || i == 4).unwrap());
            }
        }
        for travel in [-132, -55, 22, 176] {
            let mut s = state::WheelPickerState::at(1);
            s.begin_drag(1., Some(1));
            s.update_drag(travel as f32, 44., 12, looping, |_| false);
            let (row, _) = s.finish_drag((travel * 10) as f32, 44., 12, looping, true, 0., |_| false);
            println!("{}", row.unwrap());
            for frame in 1..=40 {
                s.step_motion(frame as f64 * 0.016);
                println!("{}", (s.offset() * 1e6).round() as i64 + 100000000000);
            }
        }
    }
}
"""
oil = """
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    picker_init(b, 1);
    let p = picker_column(b, 0);
    for mode in range(2) {
        picker_configure(b, 0, 12, 0, mode == 1, 44, 5);
        picker_disable(p, 2, true);
        picker_disable(p, 4, true);
        for q in range(81) {
            print(picker_nearest(p, plus(minus(picker_zero(), 4000000), times(q, 250000))))
        };
        for i in range(12) {
            if picker_enabled(p, i) {
                picker_land(p, i);
                for j in range(4) { print(picker_step(p, if j == 0 || j == 3 { 5 } else { 1 }, j > 1)) }
            }
        };
        for i in range(4) {
            picker_configure(b, 0, 12, 1, mode == 1, 44, 5);
            let down = picker_begin(b, 0, 200, 0, true);
            let y = if i < 2 { if i == 0 { 68 } else { 145 } } else { if i == 2 { 222 } else { 376 } };
            let up = picker_drag(b, "up", y, 100, true, true);
            print(picker_target(p));
            for j in range(40) {
                let changed = picker_motion(p, plus(116, times(j, 16)));
                print(picker_offset(p))
            }
        }
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    (d / "main.rs").write_text(rust)
    (d / "math.rs").write_text((wheel / "math.rs").read_text())
    (d / "state.rs").write_text(methods)
    (d / "check.oil").write_text(oil)
    subprocess.run(["rustc", "--edition=2024", d / "main.rs", "-o", d / "reference"], check=True)
    subprocess.run([os.environ.get("OIL", "../oil/bootstrap/seeds/oil-linux-x64"), "build",
                    "src/surface.oil", "src/picker.oil", d / "check.oil", "-o", d / "check"],
                   cwd=root, check=True)
    expected, actual = [list(map(int, subprocess.check_output([d / exe]).split()))
                        for exe in ("reference", "check")]
    assert len(expected) == len(actual) == 570
    diffs = []
    for i, (want, got) in enumerate(zip(expected, actual)):
        if want > 1000000:
            diffs.append(abs(want - got))
        else:
            assert want == got, (i, want, got)
    assert len(diffs) == 320
    print(f"250 exact row decisions, 320 motion samples, maximum error {max(diffs)} micro-rows")
    assert max(diffs) <= 20
