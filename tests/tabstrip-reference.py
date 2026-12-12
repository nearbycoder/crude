"""Optional differential test. Pass the local Rune d14c951 checkout as argv[1]."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]) / "crates/rune-headless/src"
strip = (src / "tab_strip.rs").read_text()
drag = (src / "tab_strip/drag.rs").read_text()


def function(name):
    start = strip.index("pub fn " + name + "(")
    return strip[start : strip.index("\n}", start) + 2]


# Keep the actual TabDragState implementation up to the first Rune event
# adapter. All input, partition and gesture math below needs only std.
rust = "\n".join(function(name) for name in (
    "next_enabled_after_close", "lane_delta_bounds", "is_over_lane", "resolve_reorder_slot"
))
rust += "\n" + drag[drag.index("pub const TAB_DRAG_SLOP"):drag.index("    /// Convenience helper")] + "}\n"
rust += """
fn main() {
    // The checkout's test expects Some(1), but is_over_lane has a
    // 100-point margin. Check the actual implementation explicitly.
    let mut sample = TabDragState::new();
    sample.begin_press(1, false, vec![40., 100., 100., 100.], 1, 4);
    sample.update_drag(2., 1., Some(40.));
    sample.update_drag(65., 0., Some(40.));
    sample.update_drag(-120., 0., Some(40.));
    assert_eq!(sample.target_index(), None);
    for mask in 0..16 {
        for active in 0..4 {
            for closed in 0..4 {
                let disabled = |i: usize| mask & (1 << i) != 0;
                if !disabled(active) && !disabled(closed) {
                    let next = next_enabled_after_close(4, closed, Some(active), disabled);
                    println!("{}", next.map_or(0, |i| i + 1 + usize::from(i >= closed)));
                }
            }
        }
    }
    for i in 0..4 {
        for dy in [0., 3., 40., 41.] {
            for dx in -320..=320 {
                let mut strip = TabDragState::new();
                let (lo, hi) = if i == 0 { (0, 1) } else { (1, 4) };
                strip.begin_press(i, i == 0, vec![40., 100., 121., 60.], lo, hi);
                strip.update_drag(dx as f32, dy, Some(40.));
                let target = strip.target_index().unwrap_or(4);
                let phase = if !strip.is_dragging() { 1 } else if target == 4 { 3 } else { 2 };
                println!("{}", phase * 10 + target);
            }
        }
    }
}
"""

oil = """
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    for mask in range(16) {
        for active in range(4) {
            for closed in range(4) {
                tabstrip_init(b, 4, 0, 160);
                for i in range(4) {
                    let bit = minus(byte_or("1248", i, 48), 48);
                    tabstrip_add(b, plus(i, 1), "A", 40, 1, (mask & bit) != 0, true);
                };
                if !tabstrip_disabled(b, active) && !tabstrip_disabled(b, closed) {
                    let select = tabstrip_select(b, plus(active, 1), true);
                    let close = tabstrip_close(b, plus(closed, 1), true);
                    print(tabstrip_selected(b))
                }
            }
        }
    };
    tabstrip_init(b, 4, 400, 321);
    tabstrip_configure(b, false, true, false, 40);
    tabstrip_add(b, 1, "Pin", 40, 0, false, false);
    tabstrip_add(b, 2, "A", 100, 1, false, false);
    tabstrip_add(b, 3, "B", 121, 1, false, false);
    tabstrip_add(b, 4, "C", 60, 1, false, false);
    for j in range(4) {
        let x = plus(420, tabstrip_edge(b, j));
        for k in range(4) {
            let dy = if k == 0 { 0 } else { if k == 1 { 3 } else { plus(38, k) } };
            for t in range(641) {
                let down = tabstrip_pointer(b, "down", x, 0, true);
                let move = tabstrip_pointer(b, "move", plus(minus(x, 320), t), dy, true);
                print(plus(times(tabstrip_phase(b), 10), tabstrip_target(b)));
                let cancel = tabstrip_pointer(b, "cancel", 0, 0, true);
            }
        }
    }
}
"""

with tempfile.TemporaryDirectory() as directory:
    d = Path(directory)
    (d / "reference.rs").write_text(rust)
    (d / "compare.oil").write_text(oil)
    subprocess.run(["rustc", "--edition=2024", d / "reference.rs", "-o", d / "reference"], check=True)
    subprocess.run([os.getenv("OIL", "../oil/bootstrap/seeds/oil-linux-x64"), "build",
                    "src/surface.oil", "src/tabstrip.oil", d / "compare.oil", "-o", d / "compare"],
                   cwd=root, check=True)
    expected = subprocess.check_output([d / "reference"]).splitlines()
    actual = subprocess.check_output([d / "compare"]).splitlines()
    for case, (a, e) in enumerate(zip(actual, expected, strict=True)):
        if a != e:
            raise AssertionError(f"case {case}: Oil {a}, Rune {e}")
    print(f"Matched {len(expected) - 4 * 4 * 641} closes and {4 * 4 * 641} drag samples")
