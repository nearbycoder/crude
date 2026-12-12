"""Optional differential check. Pass the read-only d14c951 Rune checkout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HEADLESS = Path(sys.argv[1]) / 'crates/rune-headless/src/markdown/mod.rs'
source = HEADLESS.read_text()

# Compile just the standard-library parts of the pinned module, without
# its renderer or Cargo dependencies. Avoid writing into the checkout.
rust = 'use std::ops::Range;\n'
rust += source[source.index('/// Three-state GFM'):source.index('/// Inline node')]
rust += source[source.index('/// Deterministic highlight key'):source.index('    /// Returns all highlights')]
rust += '}\n' + source[source.index('pub fn find_source_ranges'):source.index('#[cfg(test)]')]
rust += r'''
fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let s = &args[0];
    let flag = args[1] == "1";
    if args.len() == 2 {
        let state = MarkdownTaskState::parse_marker(&s[2..5]).unwrap();
        let next = if flag { state.cycle() } else { state.toggle() };
        println!("{}", apply_task_toggle(s, 2, next).unwrap());
    } else {
        let hits = find_source_ranges(s, &args[2], flag);
        for p in 0..s.len() {
            print!("{} ", hits.iter().position(|r| r.contains(&p)).map_or(0, |i| i + 1));
        }
        let mut h = MarkdownHighlightState::new();
        h.set_matches(hits.into_iter().map(|r| vec![r]).collect());
        if !h.is_empty() {
            for prev in [false, false, true, true, true] {
                print!("{} ", if prev { h.prev_match() } else { h.next_match() }.unwrap());
            }
        }
        println!("{}", h.len());
    }
}
'''
oil = r'''
fn main() -> unit needs { native, args, stdout } {
    let b = 41000;
    markdown_init(b, 500);
    let input = markdown_append(b, 0, arg(0), true, true);
    let flag = equal(arg(1), "1");
    if argc() == 2 {
        let change = markdown_toggle(b, 2, flag, true);
        for j in range(markdown_length(b)) { let out = emit_byte(markdown_byte(b, j)); };
        print("")
    } else {
        let hits = markdown_find(b, arg(2), flag, true);
        for i in range(markdown_length(b)) { write(markdown_hit(b, i)); write(" ") };
        if markdown_matches(b) > 0 {
            for k in range(5) {
                let next = markdown_next(b, k >= 2, true);
                write(markdown_active(b));
                write(" ")
            }
        };
        print(markdown_matches(b))
    }
}
'''

# Source and rendered search agree on these queries. Avoid matches in
# markup and queries that would have to cross a formatting delimiter.
cases = []
for flag in ('0', '1'):
    cases.extend((f'- [{mark}] ship', flag) for mark in ' ~xX')
    for doc in ('Hello **World** and world!', 'aaAaaAa', 'abaBaBaba', 'No matches', 'Hi HI hi'):
        cases.extend((doc, flag, query) for query in ('world', 'W', 'a', 'aa', 'aba', 'hi', ''))

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    (d / 'reference.rs').write_text(rust)
    (d / 'probe.oil').write_text(oil)
    subprocess.run(['rustc', '--edition=2021', d / 'reference.rs', '-o', d / 'reference'], check=True)
    files = ['surface', 'text', 'png', 'ui', 'widgets', 'list', 'slider', 'markdown']
    subprocess.run([os.environ['OIL'], 'build', *(ROOT / 'src' / f'{f}.oil' for f in files),
                    d / 'probe.oil', '-o', d / 'probe'], check=True)
    for case in cases:
        expected = subprocess.check_output([d / 'reference', *case])
        actual = subprocess.check_output([d / 'probe', *case])
        if expected != actual:
            raise AssertionError((case, expected, actual))
print(f'{len(cases)} Rune/Oil comparisons passed')
