"""Optional differential test. Pass the path to Rune d14c951 as argv[1].

Cargo and Oil write into a temporary directory. Only the test needs Rust.
"""

from pathlib import Path
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REV = "d14c95174d9eaa414724c7c3fc16035a522790fd"

# Emit the anchor, focus, UTF-8 bytes and a style mask per byte after
# each event. The sixth bit reports pill coverage irrespective of its id.
RUST = r'''
use rune_edit::{TextEdit, KeyEvent, Key, Mods, Mark};
fn main() {
    let mut e = TextEdit::new("").rich().with_return_inserts_newline(true);
    let mut args = std::env::args().skip(1);
    while let Some(op) = args.next() {
        match op.as_str() {
            "sel" => e.set_selection(args.next().unwrap().parse().unwrap(),
                                     args.next().unwrap().parse().unwrap()),
            "paste" => { e.paste(&args.next().unwrap()); }
            "pill" => e.insert_pill("agent:x", &args.next().unwrap()),
            s => {
                let key = match s.trim_start_matches("shift+") {
                    "left" => Key::Left, "right" => Key::Right,
                    "home" => Key::Home, "end" => Key::End,
                    "backspace" => Key::Backspace, "delete" => Key::Delete,
                    "enter" => Key::Enter,
                    k if k.starts_with("ctrl+") => Key::Command(k.chars().last().unwrap()),
                    _ => Key::Text(s.into()),
                };
                let mods = Mods { shift:s.starts_with("shift+"), cmd:s.starts_with("ctrl+"),
                                  ..Mods::default() };
                e.key(&KeyEvent { key, mods }, None);
            }
        }
        print!("{} {} ", e.anchor, e.focus);
        for byte in e.text.bytes() { print!("{byte}."); }
        print!(" ");
        for i in 0..e.text.len() {
            let mut bits = 0;
            for m in e.marks() {
                if m.range().contains(&i) {
                    bits |= match &m.mark {
                        Mark::Bold => 1, Mark::Italic => 2, Mark::Underline => 4,
                        Mark::Strike => 8, Mark::Code => 16, Mark::Pill(_) => 32, _ => 0,
                    };
                }
            }
            print!("{bits}.");
        }
        println!();
    }
}
'''

OIL = r'''
fn main() -> unit needs { native, args, stdout } {
    let b = 41000;
    let empty = richtext_value(richtext_init(b, 512, 30));
    let result_end = fold i in range(argc()) with next = 0 {
        if i != next { next } else {
            let key = arg(i);
            let paste = equal(key, "paste");
            let pill = equal(key, "pill");
            let sel = equal(key, "sel");
            let pos = richtext_value(if paste { richtext_paste(b, arg(plus(i, 1)), true) } else {
                if pill { richtext_insert_pill(b, 1, arg(plus(i, 1)), true) } else {
                    if sel {
                        richtext_select(b, coordinate(arg(plus(i, 1))), coordinate(arg(plus(i, 2))), true)
                    } else { richtext_key(b, key, true) }
                }
            });
            write(richtext_anchor(b)); write(" "); write(pos); write(" ");
            for j in range(richtext_length(b)) { write(richtext_byte(b, j)); write(".") };
            write(" ");
            for j in range(richtext_length(b)) {
                write(richtext_marks(b, j) | if richtext_pill(b, j) != 0 { 32 } else { 0 });
                write(".")
            };
            print("");
            plus(i, if sel { 3 } else { if paste || pill { 2 } else { 1 } })
        }
    };
}
'''


def compare(tmp, rune):
    revision = subprocess.check_output(["git", "-C", rune, "rev-parse", "HEAD"], text=True)
    if revision.strip() != REV:
        raise ValueError(f"Expected Rune at {REV}")
    (tmp / "src").mkdir()
    (tmp / "src/main.rs").write_text(RUST)
    (tmp / "Cargo.toml").write_text(f"""
[package]
name = "richcheck"
version = "0.1.0"
edition = "2024"
[dependencies]
rune-edit = {{ path = {json.dumps(str(rune / 'crates/rune-edit'))} }}
[patch.crates-io]
parley_engine = {{ path = {json.dumps(str(rune / 'vendor/parley_engine'))} }}
""")
    shutil.copyfile(rune / "Cargo.lock", tmp / "Cargo.lock")
    subprocess.run(["cargo", "build", "--target-dir", tmp / "target"], cwd=tmp, check=True)
    (tmp / "compare.oil").write_text(OIL)
    sources = "surface text png ui widgets list slider utf8 grapheme_data grapheme richtext"
    subprocess.run([os.environ["OIL"], "build", *[ROOT / f"src/{s}.oil" for s in sources.split()],
                    tmp / "compare.oil", "-o", tmp / "oil-check"], check=True)

    ops = [(s,) for s in ["é", "a", "b", "日", "🦀", "ctrl+b", "ctrl+i"]]
    ops += [("paste", s) for s in ["XX", "one\r\ntwo", "👩🏽‍💻", "é"]]
    ops += [("pill", "@agent"), ("pill", "@file")]
    ops += [(s,) for s in ["enter", "left", "right", "home", "end", "shift+home", "shift+end",
                           "shift+right", "shift+left", "delete", "backspace", "ctrl+z", "ctrl+y"]]
    ops += [("sel", "0", "2"), ("sel", "2", "5"), ("sel", "11", "3"), ("sel", "0", "0")]
    rng = random.Random(521)
    for trial in range(1000):
        events = rng.choices(ops, k=30)
        args = [word for op in events for word in op]
        rust = subprocess.check_output([tmp / "target/debug/richcheck", *args]).splitlines()
        oil = subprocess.check_output([tmp / "oil-check", *args]).splitlines()
        if len(rust) != len(events) or len(oil) != len(events):
            raise AssertionError(f"Missing states in sequence {trial}")
        for i, (want, got) in enumerate(zip(rust, oil)):
            if want != got:
                raise AssertionError(f"{events[:i + 1]!r}\nRune {want!r}\nOil  {got!r}")
    print("Matched text, selection and mark masks after 30,000 events")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        compare(Path(directory), Path(sys.argv[1]).resolve())
