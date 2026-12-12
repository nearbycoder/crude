"""Compare Oil with the pure table primitives in a local Rune d14c951 checkout."""
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]) / "crates/rune-headless/src/table.rs"
lines = source.read_text().splitlines(keepends=True)
# Use the reference implementation unchanged. Only the external event
# types are replaced, so this test doesn't need Rune's GUI dependencies.
rust = """
use std::cmp::Ordering;
#[derive(Clone, Copy, Default)]
pub struct Mods { alt:bool, cmd:bool, ctrl:bool, logo:bool, shift:bool }
#[derive(Copy, Clone)]
pub enum Key { Up, Down, Left, Right, Home, End, PageUp, PageDown }
pub enum Direction { Ltr, Rtl, Auto }
pub struct KeyEvent { key:Key, mods:Mods }
""" + "".join(lines[33:222] + lines[265:288] + lines[302:327]) + """
fn main() {
    let mut order: Vec<_> = (0..7).map(|c| c.to_string()).collect();
    for i in 0..1000 {
        let widths: Vec<_> = order.iter().map(|id| (61 + id.parse::<usize>().unwrap()*17%79) as f32).collect();
        let from = i%7;
        let to = target_column_slot(&widths, from, (i*137%1201) as f32 - 600.);
        if let Some(next) = reorder_visible_columns(&order, &order, from, to) {
            order = next;
        }
        println!("{} {}", to, order.join(""));
    }
    let mut s = CellSelection::default();
    s.select(CellCoord::new(2,3));
    let mut sort = None;
    for w in [0., 19., 48., 97., 200., 500.] {
        sort = cycle_sort_optional(sort.map(|v| ("a",v)), "a");
        println!("{}", match sort {None=>0, Some(SortDir::Ascending)=>1, _=>2});
        println!("{}", clamp_column_width(w,48.,200.));
    }
    for (i,k) in std::env::args().skip(1).enumerate() {
        let mods = Mods {ctrl:k.contains("ctrl"), shift:k.contains("shift"), ..Default::default()};
        use Key::*;
        let key = match k.split('+').last().unwrap() {
            "up"=>Up, "down"=>Down, "left"=>Left, "right"=>Right, "home"=>Home,
            "end"=>End, "pageup"=>PageUp, "pagedown"=>PageDown, _=>unreachable!()
        };
        let dir = if i%3 == 0 {Direction::Rtl} else {Direction::Ltr};
        let handled = s.handle_key(&KeyEvent{key,mods},dir,2048,256,8).is_some();
        let a = s.active.unwrap();
        let b = s.anchor.unwrap();
        println!("{} {} {} {} {}", handled as u8, a.row, a.col, b.row, b.col);
    }
}
"""
oil = """
fn main() -> unit needs { args, native, stdout } {
    let b = 41000;
    spreadsheet_init(b, 33, 0, 7, 0, 456, 8, 60, 76, 140);
    for c in range(7) {
        let size = spreadsheet_resize(b, c, plus(61, times(c, 17) % 79), true);
    };
    for j in range(1000) {
        let from = j % 7;
        let to = spreadsheet_target(b, from, 600, times(j, 137) % 1201);
        let moved = spreadsheet_reorder(b, from, to, true);
        write(to); write(" ");
        for k in range(7) { write(spreadsheet_column_id(b, k)) };
        print("")
    };
    spreadsheet_init(b, 3000, 2048, 256, 2, 456, 8, 60, 76, 140);
    let start = spreadsheet_select(b, 2, 3, false, true);
    for i in range(6) {
        let sort = spreadsheet_sort(b, 0, 44000, 5000, true);
        print(spreadsheet_direction(b, 0));
        let v = if i == 0 { 0 } else { if i == 1 { 19 } else { if i == 2 { 48 } else {
            if i == 3 { 97 } else { if i == 4 { 200 } else { 500 } }
        } } };
        print(spreadsheet_clamp(v, 48, 200))
    };
    for i in range(argc()) {
        match spreadsheet_key(b, arg(i), i % 3 == 0, true) {
            ok(value) { write("1 ") }
            err(code) { write("0 ") }
        };
        write(spreadsheet_row(b)); write(" "); write(spreadsheet_col(b)); write(" ");
        write(spreadsheet_anchor_row(b)); write(" "); print(spreadsheet_anchor_col(b))
    }
}
"""

rng = random.Random(7)
names = "up down left right home end pageup pagedown".split()
keys = [rng.choice(["", "shift+", "ctrl+shift+", "ctrl+"]) + rng.choice(names)
        for _ in range(2000)]
modules = "surface text png ui widgets list slider spreadsheet".split()
with tempfile.TemporaryDirectory() as path:
    d = Path(path)
    (d / "reference.rs").write_text(rust)
    (d / "compare.oil").write_text(oil)
    subprocess.run(["rustc", "--edition=2024", d / "reference.rs", "-o", d / "ref"], check=True)
    subprocess.run([os.environ["OIL"], "build", *[root / f"src/{m}.oil" for m in modules],
                    d / "compare.oil", "-o", d / "sheet"], check=True)
    reference = subprocess.check_output([d / "ref", *keys]).splitlines()
    actual = subprocess.check_output([d / "sheet", *keys]).splitlines()
    for i, (expected, got) in enumerate(zip(reference, actual, strict=True)):
        if expected != got:
            sys.exit(f"Mismatch at line {i+1}, Rune {expected!r}, Oil {got!r}")
    print("Matched 1,000 column drops, 2,000 key events, six sort directions and six width clamps")
