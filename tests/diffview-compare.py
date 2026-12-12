"""Compare the Oil model to an unmodified local Rune checkout (d14c951)."""

import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUST = """
// Supply just the event types the unmodified headless state imports from
// the Rune window library. All range filtering and key handling are Rune's.
extern crate self as rune;
use model::{FileDiff, LineKind, Side};
use pairs::SplitRow;
use rows::{DiffKeyAction, DiffLineRange, DiffLineRef, DiffMode};
enum Key { Command(char), Up, Down, PageUp, PageDown, Home, End, Left, Right, Text(String), Enter, Escape }
#[derive(Default)]
struct Mods { shift: bool, cmd: bool, ctrl: bool, alt: bool, logo: bool }
struct KeyEvent { key: Key, mods: Mods }

fn clipboard(st: &mut state::DiffState, side: Option<Side>) {
    st.set_mode(if side.is_some() { DiffMode::Split } else { DiffMode::Unified });
    let mut points = vec![];
    for (hunk, h) in st.files()[0].hunks.iter().enumerate() {
        for (line, l) in h.lines.iter().enumerate() {
            if side == Some(Side::Old) && l.old.is_none() || side == Some(Side::New) && l.new.is_none() {
                continue;
            }
            let side = side.unwrap_or(if l.new.is_some() { Side::New } else { Side::Old });
            points.push(DiffLineRef { file: 0, hunk, line, side });
        }
    }
    if points.is_empty() { print!("-"); return; }
    st.set_selection(Some(DiffLineRange { anchor: points[0], focus: *points.last().unwrap() }));
    let key = KeyEvent { key: Key::Command('c'), mods: Mods::default() };
    let DiffKeyAction::CopyText(text) = st.handle_key(&key, 5) else { panic!("copy ignored") };
    print!("{}:{}", text.len(), text);
}

fn main() {
    let a: Vec<_> = std::env::args().collect();
    let file = model::FileDiff::from_texts_with_context("file", &a[1], &a[2], a[3].parse().unwrap());
    for h in &file.hunks {
        for (i, l) in h.lines.iter().enumerate() {
            let c = l.changes.first().cloned().unwrap_or(0..0);
            let distance = l.pair.map_or(0, |j| i.abs_diff(j));
            print!("{},{},{},{},{},{} ", l.old.unwrap_or(0), l.new.unwrap_or(0),
                   c.start, c.end, distance, l.no_newline as u8);
        }
        print!("/");
    }
    let mut st = state::DiffState::new(vec![file]);
    clipboard(&mut st, None);
    clipboard(&mut st, Some(Side::Old));
    clipboard(&mut st, Some(Side::New));
}
"""
OIL = """
// Drag over all navigable rows. Reverse the old-side drag to check ordering.
fn check_clipboard(b: u64, side: u64) -> unit needs { native, stdout } {
    let count = diffview_rows(b);
    let active = fold j in range(count) with started = false {
        let row = if side == 0 && diffview_split(b) { minus(count, j) } else { plus(j, 1) };
        if diffview_hit(b, row, side) == 0 { started } else {
            let step = diffview_pointer(b, if started { "move" } else { "down" }, row, side, true);
            true
        }
    };
    if active {
        let released = diffview_pointer(b, "up", 0, side, true);
        let copied = diffview_key(b, "ctrl+c", 5, true);
        let size = diffview_clipboard(b, 44800);
        write(size); write(":");
        for i in range(size) { let sent = emit_byte(cell(plus(44800, i))); };
        let clear = diffview_key(b, "escape", 5, true);
    } else { write("-") }
}

fn main() -> unit needs { native, args, stdout } {
    let b = 41000;
    let context = minus(byte_or(arg(2), 0, 48), 48);
    match diffview_init(b, 44800, arg(0), arg(1), context) {
        ok(count) {
            for j in range(cell(41002)) {
                let i = plus(j, 1);
                let e = diffview_edit(b, i);
                if diffview_hunk(b, i) != 0 {
                    let l = diffview_line(b, if cell(e) != 0 { cell(e) } else { cell(plus(e, 1)) });
                    let pair = cell(plus(e, 2));
                    write(cell(e)); write(","); write(minus(cell(plus(e, 1)), cell(b))); write(",");
                    write(cell(plus(l, 4))); write(","); write(cell(plus(l, 5))); write(",");
                    write(if pair == 0 { 0 } else { distance(i, pair) }); write(",");
                    write(cell(plus(l, 2))); write(" ");
                    if i == cell(41002) || diffview_hunk(b, plus(i, 1)) == 0 { write("/") }
                }
            };
            check_clipboard(b, 1);
            let split = diffview_key(b, "tab", 5, true);
            check_clipboard(b, 0);
            check_clipboard(b, 1)
        }
        err(e) { let failed = fault("diff rejected", e); }
    }
}
"""


def cases():
    rng = random.Random(12)

    def lines():
        items = rng.choices(['a', 'b', 'c', 'a b', 'a c', '', 'abc'], k=rng.randint(1, 19))
        return '\n'.join(items) + rng.choice(['', '\n'])

    def words():
        return ''.join(rng.choices(' a_1.!é🔑雪\tb', k=rng.randint(1, 25)))

    def repeated(n):
        return '\n'.join(rng.choices('abbcd', k=n)) + '\n'

    def unicode_lines(n):
        return ''.join(''.join(rng.choices('ab!😆🦇🪴ὥ😊😤😀', k=rng.randint(1, 12))) + '\n'
                       for _ in range(n))

    for _ in range(3000):
        yield lines(), lines(), rng.randint(0, 3)
    for _ in range(1200):
        yield words(), words(), 1
    rng.seed(12)
    for _ in range(2000):
        n = rng.randint(1, 95)
        yield repeated(n), repeated(96 - n), rng.randint(0, 4)
    for _ in range(1000):
        yield unicode_lines(1), unicode_lines(3), 1


def compare(tmp, rune):
    src = rune / 'crates/rune-headless/src/diff'
    modules = ['model', 'compute', 'pairs', 'myers', 'words', 'rows', 'state']
    imports = ''.join(f'#[path={json.dumps(str(src / (m + ".rs")), ensure_ascii=False)}] mod {m};\n'
                      for m in modules)
    rust, oil = tmp / 'reference', tmp / 'diffview'
    (tmp / 'main.rs').write_text(imports + RUST)
    (tmp / 'main.oil').write_text(OIL)
    subprocess.run(['rustc', '--edition=2024', '-Adead_code', tmp / 'main.rs', '-o', rust], check=True)
    sources = [ROOT / 'src' / (name + '.oil') for name in ['surface', 'utf8', 'diffview']]
    subprocess.run([os.environ.get('OIL', 'oil'), 'build', *sources, tmp / 'main.oil', '-o', oil], check=True)
    for count, (a, b, context) in enumerate(cases(), 1):
        expected, got = (subprocess.check_output([exe, a, b, str(context)], timeout=5)
                         for exe in (rust, oil))
        if expected != got:
            raise AssertionError((count, a, b, context, expected, got))
    print(f'{count} cases matched hunk boundaries, line numbers, spans, pair distances, '
          'EOF flags and three drag/copy scans')


def check_gallery(command):
    def tree(events):
        return json.loads(subprocess.check_output([*command, 'tree', 'diffview', *events.split()]))

    def review(events):
        return next(row for row in tree(events)['children'] if 'review' in row)

    drag = 'grab 100 100 move 350 152'
    assert tree(drag)['dragging'] and tree(drag)['selection'] == [4, 9]
    assert tree('home ' + drag + ' escape') == tree('home')
    copied = tree(drag + ' release 350 152 ctrl+c')
    assert copied['clipboard'] == '08:20  PIER 2\n08:45  PIER 2\n09:00  MILL'
    split = tree('tab grab 367 116 move 100 290 release 100 290 ctrl+c tab escape')
    assert split['clipboard'] == '08:45  PIER 2\n09:00  MILL\n11:40  LIGHT\n12:30  DUNES\n13:15  WHARF'
    assert split['clipboardBytes'] == len(split['clipboard'].encode())
    note = 'tap 100 130 m'
    expanded = review(note)
    assert expanded['role'] == 'button' and expanded['expanded']
    assert expanded['label'] == 'Collapse review 1 on new line 2'
    assert expanded['children'] == [{'role': 'text', 'label': 'CONFIRM THE LATER DEPARTURE'}]
    folded = note + ' tap 300 150 tab e c c'
    closed = review(folded)
    assert closed['point'] == expanded['point'] == 7 and not closed['expanded']
    assert closed['label'] == 'Expand review 1 on new line 2' and 'children' not in closed
    assert review(folded + ' n f tab') == expanded
    print('Gallery drag, cancel, clipboard and review labels passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        compare(Path(directory), Path(sys.argv[1]).resolve())
    if len(sys.argv) > 2:
        check_gallery(sys.argv[2:])
