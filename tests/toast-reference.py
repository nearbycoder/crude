"""Compare the Oil stack with Rune d14c951's actual step and Effects implementations."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


# Clock samples precede input. Avoid Rune's 1 ms early-close tolerance by
# sampling exactly at deadlines. Include two timers expiring in a single tick.
steps = [
    (0, 'show(1, None, now)', 'show(b, 1, "A", "", 0, true)'),
    (0, 'show(2, Some(5.), now)', 'show(b, 2, "B", "", 5000, false)'),
    (1000, 'PointerOver { now }', 'hover(b, 0, 320, 200, 280, true)'),
    (2000, 'Pressed { now }', 'pointer(b, 0, 320, "down", 200, 280, true)'),
    (3000, 'PointerLeft { now }', 'pointer(b, 0, 320, "move", 400, 280, true)'),
    (8000, 'Page { page: ToastPage::Hidden, now }', 'pause(b, true)'),
    (9000, 'Released { now }', 'pointer(b, 0, 320, "up", 400, 280, true)'),
    (10000, 'Page { page: ToastPage::Shown, now }', 'pause(b, false)'),
    (11000, 'show(2, Some(6.), now)', 'show(b, 2, "B", "", 6000, false)'),
    (12000, 'show(1, None, now)', 'show(b, 1, "A", "", 0, true)'),
    (13000, 'Hotkey { now }', 'expand(b, true)'),
    (14000, 'show(3, Some(4.), now)', 'show(b, 3, "C", "", 4000, false)'),
    (15000, 'Escape { now }', 'expand(b, false)'),
    (19000, 'Tick { now }', 'tick(b, 19000)'),
]

crates = Path(sys.argv[1]).resolve() / "crates"
state = (crates / "rune-headless/src/toast.rs").read_text()
machine = crates / "rune-core/src/machine.rs"
rust = f'#[path={json.dumps(str(machine))}] mod machine;\nuse machine::Effects;\n'
rust += state[state.index("pub const GAP:"):state.index("/// Headless live-region toast builder")]
rust += """
fn show(key: u64, secs: Option<f64>, now: f64) -> ToastEvent<()> {
    ToastEvent::Shown { key: key.to_string(), options: (), secs, now }
}
fn step(stack: &mut ToastStack<()>, now: f64, event: ToastEvent<()>) {
    for effect in stack.step(event) {
        match effect {
            ToastEffect::Pulse(id) => print!("P{id} "),
            ToastEffect::Closed(id) => print!("C{id} "),
            _ => {}
        }
    }
    print!("{} {}", stack.stack().expanded() as u8,
           matches!(stack.stack(), ToastStackState::Held { .. }) as u8);
    for entry in stack.entries().iter().rev() {
        let left = match entry.timer {
            ToastTimer::Forever => 0.,
            ToastTimer::Paused { left } => left,
            ToastTimer::Running { due } => due - now,
        };
        print!(" {}/{}", entry.id, (left * 1000.).round());
    }
    println!();
}
fn main() {
    use ToastEvent::*;
    let mut stack = ToastStack::default();
"""
oil = """
fn trace(b: u64) -> unit needs { native, stdout } {
    if toast_pulse_ms(b) == 400 { write("P"); write(toast_id(b, 0)); write(" ") };
    for j in range(toast_event_count(b)) {
        ensure(toast_event_reason(b) == toast_timeout(), "unexpected dismissal");
        match toast_take_event(b) {
            ok(id) { write("C"); write(id); write(" ") }
            err(code) { let ignored = fault("missing dismissal", code); }
        }
    };
    write(if toast_expanded(b) { "1 " } else { "0 " });
    write(if toast_held(b) { "1" } else { "0" });
    for i in range(toast_count(b)) {
        write(" "); write(toast_id(b, i)); write("/"); write(toast_remaining(b, i))
    };
    print("")
}
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    toast_init(b);
"""
for i, (ms, event, call) in enumerate(steps):
    rust += f"let now = {ms}. / 1000.; step(&mut stack, now, {event});\n"
    oil += f"let time{i} = toast_tick(b, {ms}); let event{i} = toast_{call}; trace(b);\n"

with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    (tmp / "ref.rs").write_text(rust + "}\n")
    (tmp / "trace.oil").write_text(oil + "}\n")
    subprocess.run(["rustc", "--edition=2024", "-Adead_code", tmp / "ref.rs", "-o", tmp / "ref"], check=True)
    src = Path(__file__).resolve().parents[1] / "src"
    files = [src / f"{name}.oil" for name in ("surface", "text", "png", "ui", "widgets", "list", "slider", "toast")]
    subprocess.run([os.environ.get("OIL", "../oil/bootstrap/seeds/oil-linux-x64"), "build",
                    *files, tmp / "trace.oil", "-o", tmp / "trace"], check=True)
    expected = subprocess.check_output([tmp / "ref"]).splitlines()
    actual = subprocess.check_output([tmp / "trace"]).splitlines()
    for i, (a, b) in enumerate(zip(expected, actual, strict=True)):
        if a != b:
            raise SystemExit(f"Step {steps[i]} differs. Rune {a!r}, Oil {b!r}")
    print(f"Matched {len(expected)} toast states and effects")
