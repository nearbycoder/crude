"""Compare a public state trace with the pinned Rune sources, without Cargo."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

# Method pairs for NavigationStackState<(route, payload)> and its Oil adapter.
# Include interruptions, a repeated route, a missing payload, a partial swipe,
# a paused fast flick, a committed flick and a reduced-motion pop.
events = [
    ("pop_at(0.0)", "pop(b, 0, true)"),
    ("push_at((1,0), 1.0)", 'push(b, "list", 0, 1000, true)'),
    ("push_at((2,1), 1.1)", 'push(b, "detail", 1, 1100, true)'),
    ("finish_transition(machine::Attempt(1))", "finish(b, 1)"),
    ("push_at((2,2), 1.2)", 'push(b, "detail", 2, 1200, true)'),
    ("push_at((2,1), 1.3)", 'push(b, "detail", 1, 1300, true)'),
    ("push_at((1,0), 1.4)", 'push(b, "list", 0, 1400, true)'),
    ("pop_to_at(&(2,1), 1.5)", 'pop_to(b, "detail", 1, 1500, true)'),
    ("replace((3,0))", 'replace(b, "settings", 0, true)'),
    ("pop_to_at(&(2,99), 1.6)", 'pop_to(b, "detail", 99, 1600, true)'),
    ("pop_to_at(&(1,0), 1.7)", 'pop_to(b, "list", 0, 1700, true)'),
    ("poll(2.1)", "poll(b, 2100)"),
    ("begin_swipe(400.0, 3.0)", "begin_swipe(b, 400, 3000, true)"),
    ("update_swipe(100.0, 400.0, 4.0)", "move_swipe(b, 100, 4000, true)"),
    ("end_swipe(None, false, 4.02)", "end_swipe(b, false, 4020, true)"),
    ("poll(4.11)", "poll(b, 4110)"),
    ("begin_swipe(400.0, 5.0)", "begin_swipe(b, 400, 5000, true)"),
    ("update_swipe(60.0, 400.0, 5.05)", "move_swipe(b, 60, 5050, true)"),
    ("end_swipe(None, false, 5.25)", "end_swipe(b, false, 5250, true)"),
    ("begin_swipe(400.0, 6.0)", "begin_swipe(b, 400, 6000, true)"),
    ("update_swipe(60.0, 400.0, 6.05)", "move_swipe(b, 60, 6050, true)"),
    ("end_swipe(None, false, 6.06)", "end_swipe(b, false, 6060, true)"),
    ("set_reduced_motion(true)", "reduced_motion(b, true)"),
    ("push_at((2,7), 7.0)", 'push(b, "detail", 7, 7000, true)'),
    ("push_at((3,0), 7.1)", 'push(b, "settings", 0, 7100, true)'),
    ("pop_to_root_at(7.2)", "pop_to_root(b, 7200, true)"),
]

# Only the unused key decoder needs these type stubs. Both state machine
# modules compile unchanged from the caller's checkout.
rust = """
extern crate self as rune;
#[derive(Clone, Copy)] pub struct Mods { shift:bool, cmd:bool, alt:bool, ctrl:bool, logo:bool }
pub enum Key { BrowserBack, Other }
pub struct KeyEvent { mods:Mods, key:Key }
use navigation_stack::{NavigationPhase::*, NavigationDirection::*, NavigationStackState};
fn trace(n: &NavigationStackState<(u64,u64)>) {
    let phase = match n.phase() {
        Idle => 0, Pushing{..} => 1, Popping{..} => 2, Swiping{..} => 3, CancellingSwipe{..} => 4
    };
    let direction = match n.last_direction() {
        None => 0, Some(Push) => 1, Some(Pop) => 2, Some(Replace) => 3
    };
    print!("{} {} {} {}", n.focus_generation(), direction, phase, n.swipe_offset());
    for (id, value) in n.entries() { print!(" {id}/{value}"); }
    println!();
}
fn main() {
    let mut n = NavigationStackState::new((0,0));
    trace(&n);
"""
oil = """
fn navigation_trace(b: u64) -> unit needs { native, stdout } {
    write(navigation_generation(b)); write(" "); write(navigation_direction(b));
    write(" "); write(navigation_phase(b)); write(" "); write(navigation_offset(b));
    for i in range(navigation_depth(b)) {
        write(" "); write(navigation_id(b,i)); write("/"); write(navigation_payload(b,i))
    };
    print("")
}
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    navigation_init(b, 4, 8, "app", "home", 0, 0);
    let list = navigation_register(b, "list", 0);
    let detail = navigation_register(b, "detail", 0);
    let settings = navigation_register(b, "settings", 0);
    navigation_trace(b);
"""

ref = Path(sys.argv[1]).resolve() / "crates"
project = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    for module, crate in [("machine", "rune-core"), ("navigation_stack", "rune-headless")]:
        path = ref / crate / "src" / (module + ".rs")
        rust = f'#[path={json.dumps(str(path))}] mod {module};\n' + rust
    for i, (method, call) in enumerate(events):
        rust += f"let _ = n.{method}; trace(&n);\n"
        oil += f"let step{i} = navigation_{call}; navigation_trace(b);\n"
    (tmp / "reference.rs").write_text(rust + "}\n")
    (tmp / "trace.oil").write_text(oil + "}\n")
    subprocess.run(["rustc", "--edition=2024", "-Adead_code", tmp / "reference.rs",
                    "-o", tmp / "reference"], check=True)
    subprocess.run([os.environ.get("OIL", "../oil/bootstrap/seeds/oil-linux-x64"), "build",
                    project / "src/surface.oil", project / "src/navigation.oil",
                    tmp / "trace.oil", "-o", tmp / "trace"], check=True)
    expected = subprocess.check_output([tmp / "reference"]).splitlines()
    actual = subprocess.check_output([tmp / "trace"]).splitlines()
    for i, (a, b) in enumerate(zip(expected, actual, strict=True)):
        if a != b:
            raise SystemExit(f"Step {i} differs. Rune {a!r}, Oil {b!r}")
    print(f"Matched {len(expected)} navigation states")
