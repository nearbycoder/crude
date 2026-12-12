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
fn main() {
    let a: Vec<_> = std::env::args().collect();
    let file = model::FileDiff::from_texts_with_context("file", &a[1], &a[2], a[3].parse().unwrap());
    for h in file.hunks {
        for (i, l) in h.lines.iter().enumerate() {
            let c = l.changes.first().cloned().unwrap_or(0..0);
            let distance = l.pair.map_or(0, |j| i.abs_diff(j));
            print!("{},{},{},{},{},{} ", l.old.unwrap_or(0), l.new.unwrap_or(0),
                   c.start, c.end, distance, l.no_newline as u8);
        }
        print!("/");
    }
}
"""
OIL = """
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
            }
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
    modules = ['model', 'compute', 'pairs', 'myers', 'words']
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
    print(f'{count} cases matched hunk boundaries, line numbers, spans, pair distances and EOF flags')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        compare(Path(directory), Path(sys.argv[1]).resolve())
