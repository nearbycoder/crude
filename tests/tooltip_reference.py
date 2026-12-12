"""Optional differential test. Run from Crude with OIL set and a trusted Rune d14c951 checkout."""

import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]) / "crates/rune-headless/src"


def extract(module, start, end):
    code = (source / f"{module}.rs").read_text()
    lo = code.index(start)
    return code[lo:code.index(end, lo)]


# Compile the actual methods without Cargo or a window. Supply just the
# supporting enums, builder setter macro and zero/one-effect container.
rust = """
#![allow(dead_code, private_interfaces)]
#[derive(Clone, Copy, Debug, PartialEq)]
enum Side { Bottom, Top, Right, Left }
#[derive(Clone, Copy, Debug, PartialEq)]
enum Align { Start, Center, End }
struct Effects<T>(Option<T>);
impl<T> Effects<T> {
    fn one(x: T) -> Self { Self(Some(x)) }
    fn none() -> Self { Self(None) }
}
macro_rules! builder_setters {
    ((set(bool): $($f:ident),+)) => {$(fn $f(mut self, x: bool) -> Self { self.$f = x; self })+}
}
"""
rust += extract("overlay", "#[derive", "/// A transparent")
rust += extract("floating", "pub const DEFAULT_MARGIN", "    /// Attaches Rune") + "}\n"
rust += extract("tooltip", "const TICK_EPS", "/// Standard tooltip surface")
rust += extract("tooltip", "fn sanitize_delay", "#[derive(Default)]\nstruct FloatingHintCore")
rust += """
fn main() {
    use TooltipEvent::*;
    let mut state = TooltipState::tooltip();
    for line in std::io::stdin().lines() {
        let line = line.unwrap();
        let v: Vec<u32> = line.split_whitespace().map(|n| n.parse().unwrap()).collect();
        match v[..] {
            [0, x, y, w, h, pw, ph, s, a, gap, mode] => {
                let side = [Side::Bottom, Side::Top, Side::Right, Side::Left][s as usize];
                let align = [Align::Start, Align::Center, Align::End][a as usize];
                let anchor = [x, y, x+w, y+h].map(|p| p as f32);
                let r = FloatingPlacement::new(Placement::from_parts(side, align))
                    .round(true).gap(gap as f32).flip(mode & 1 != 0).flip_align(mode & 2 != 0)
                    .compute(anchor, (pw as f32, ph as f32), (400., 300.));
                let flags = r.flipped_side as u8 + 2*r.flipped_align as u8 + 4*r.shifted as u8;
                println!("{} {} {} {} {}", r.rect[0], r.rect[1], r.side as u8, r.align as u8, flags);
            }
            [1, card] => state = if card == 0 { TooltipState::tooltip() } else { TooltipState::hover_card() },
            [2, i, ms] => {
                let now = ms as f64 / 1000.;
                let event = [TriggerEnter{now}, TriggerLeave{now}, ContentEnter{now}, ContentLeave{now},
                    Focus{now}, Blur{now}, Escape{now}, Press{now}, Tick{now}][i as usize];
                let effect = match state.step(event).0 {
                    None => 0, Some(TooltipEffect::WakeAt(_)) => 1,
                    Some(TooltipEffect::Opened) => 2, Some(TooltipEffect::Closed) => 3,
                };
                let phase = match state.phase() {
                    TooltipPhase::Closed => 0, TooltipPhase::Opening{..} => 1,
                    TooltipPhase::Open => 2, TooltipPhase::Closing{..} => 3,
                };
                let millis = |s: Option<f64>| (s.unwrap_or(0.) * 1000.).round();
                println!("{} {} {} {}", effect, phase, millis(state.next_due()), millis(state.last_closed()));
            }
            _ => unreachable!(),
        }
    }
}
"""

oil = """
fn tooltip_probe(b: u64, event: bytes, now: u64) -> unit needs { native, stdout } {
    match tooltip_step(b, event, now, true) {
        ok(effect) { write(effect) }
        err(code) { let failed = fault("bad event", code); }
    };
    write(" "); write(tooltip_phase(b)); write(" "); write(tooltip_due(b));
    write(" "); print(tooltip_last_closed(b))
}
fn tooltip_dump(b: u64, r: result) -> unit needs { native, stdout } {
    match r {
        ok(value) { write(tooltip_x(b)) }
        err(code) { let failed = fault("bad placement", code); }
    };
    write(" "); write(tooltip_y(b)); write(" "); write(tooltip_side(b));
    write(" "); write(tooltip_align(b)); write(" "); print(tooltip_flags(b))
}
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    tooltip_tip(b);
    let r = tooltip_boundary(b, 0, 0, 400, 300, 8);
"""

rng = random.Random(53)
cases = []
for i in range(1200):
    x, y = rng.randrange(400), rng.randrange(300)
    args = [
        x, y, rng.randint(1, 400 - x), rng.randint(1, 300 - y),
        rng.randint(1, 450), rng.randint(1, 330), i % 4, i // 4 % 3, i % 25, i // 12 % 4,
    ]
    cases.append([0, *args])
    oil += f"    tooltip_dump(b, tooltip_place(b, {', '.join(map(str, args))}));\n"

names = "trigger-enter trigger-leave content-enter content-leave focus blur escape press tick".split()
for card, preset in enumerate(["tip", "card"]):
    cases.append([1, card])
    oil += f"    tooltip_{preset}(b);\n"
    ms = 0
    for _ in range(600):
        event = rng.choice([*range(9), 0, 1, 8, 8, 8])
        ms += rng.randint(1, 750)
        cases.append([2, event, ms])
        oil += f'    tooltip_probe(b, "{names[event]}", {ms});\n'
oil += "}\n"

with tempfile.TemporaryDirectory() as directory:
    d = Path(directory)
    (d / "probe.oil").write_text(oil)
    (d / "probe.rs").write_text(rust)
    subprocess.run(["rustc", "--edition=2024", d / "probe.rs", "-o", d / "rust"], check=True)
    subprocess.run([
        os.environ["OIL"], "build", "src/surface.oil", "src/tooltip.oil",
        d / "probe.oil", "-o", d / "probe",
    ], check=True)
    data = "".join(" ".join(map(str, case)) + "\n" for case in cases)
    expected = subprocess.check_output([d / "rust"], input=data, text=True).splitlines()
    actual = subprocess.check_output([d / "probe"], text=True).splitlines()
    rows = [case for case in cases if case[0] != 1]
    for i, (case, a, b) in enumerate(zip(rows, expected, actual, strict=True)):
        if a != b:
            raise SystemExit(f"Row {i}, input {case}, Rune {a}, Oil {b}")
    print("Matched 1200 rounded placements and 1200 tooltip and hover-card steps")
