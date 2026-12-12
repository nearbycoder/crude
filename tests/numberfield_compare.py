"""Optional decimal oracle. Run with the path to Rune d14c951 and OIL set."""
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = Path(sys.argv[1]).resolve() / 'crates/rune-headless/src/number_field'
# Compile Rune's actual FixedDecimalCodec with just its trait and separator
# helpers. No Rune runtime, Cargo downloads, or edits to the checkout.
spec = (REFERENCE / 'spec.rs').read_text()
codec = (REFERENCE / 'codec.rs').read_text()
rust = ('mod spec {\n' + spec[spec.index('pub fn normalize_zero'):spec.index('/// Rounds')]
        + spec[spec.index('pub(super) const fn sanitize_decimal_separator'):spec.index('fn format_number_with_sep')]
        + '}\nmod codec {\n' + codec[codec.index('pub enum CodecDraft'):codec.index('/// Result of committing')]
        + codec[codec.index('pub trait NumberFieldCodec'):codec.index('impl<T: NumberFieldCodec')]
        + '}\n#[path = "decimal.rs"] mod decimal;\n' + r'''
use codec::{NumberFieldCodec, CodecDraft};
use decimal::FixedDecimalCodec;
fn main() {
    for raw in std::env::args().skip(1) {
        let c = FixedDecimalCodec::new(2).range_scaled(-10000..=10000)
            .fixed_decimals(true).allow_empty(false).step_scaled(25);
        let (draft, accepted) = match c.parse_draft(&raw) {
            CodecDraft::Empty | CodecDraft::Invalid => (3, "1.50".to_string()),
            CodecDraft::Intermediate => (2, "1.50".to_string()),
            CodecDraft::Valid(v) => (1, v),
        };
        let committed = c.commit(&raw, Some(&accepted)).unwrap();
        let next = c.step(Some(&committed), 1).unwrap();
        println!("{draft} {accepted} {committed} {next}");
    }
}
''')
oil = '''
fn numberfield_sample() -> unit needs { native, stdout } {
    let n = numberfield_format(41000, numberfield_value(41000), 41200, false);
    let sent = write_cells(41200, n);
}
fn main() -> unit needs { native, args, stdout } {
    for i in range(argc()) {
        numberfield_init(41000, 2, "-100", "100", "0.25", "1.50", true, false);
        let selected = numberfield_focus(41000, true, true, true);
        let edited = numberfield_text(41000, arg(i), true);
        write(numberfield_draft(41000));
        write(" ");
        numberfield_sample();
        let commit = numberfield_commit(41000, false, true);
        write(" ");
        numberfield_sample();
        let step = numberfield_step(41000, true, 1, true);
        write(" ");
        numberfield_sample();
        print("")
    }
}
'''
cases = ['', ' ', '-', '+', '.', '+.', '-.', '1.', '2.0.', '1e3', 'inf', 'NaN',
         'a', '++2', '--0', ' -0.00 ', '1.235', '-1.235', '.002', '3,50', '.1',
         '  +01.50  ', '-99.9999', '100.001', '9' * 128, '-' + '9' * 127]
rng = random.Random(345)
for _ in range(500):
    sign = rng.choice(['', '+', '-'])
    digits = str(rng.randrange(1600000)).zfill(7)
    cases.append(sign + digits[:3] + '.' + digits[3:rng.randrange(3, 8)])
    cases.append(''.join(rng.choices(' 0123456789+-.', k=rng.randrange(1, 16))))
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    (d / 'decimal.rs').write_bytes((REFERENCE / 'decimal.rs').read_bytes())
    (d / 'probe.rs').write_text(rust)
    (d / 'probe.oil').write_text(oil)
    subprocess.run(['rustc', '--edition=2024', '-Adead_code', d / 'probe.rs', '-o', d / 'rune'], check=True)
    sources = ['surface', 'text', 'png', 'ui', 'widgets', 'list', 'slider', 'editor', 'numberfield']
    subprocess.run([os.environ['OIL'], 'build', *(ROOT / 'src' / (s + '.oil') for s in sources),
                    d / 'probe.oil', '-o', d / 'crude'], check=True)
    for i in range(0, len(cases), 64):
        inputs = cases[i:i + 64]
        expected, actual = [subprocess.check_output([d / binary, *inputs]).splitlines()
                            for binary in ('rune', 'crude')]
        for raw, want, got in zip(inputs, expected, actual, strict=True):
            if want != got:
                raise RuntimeError((raw, want, got))
print(f'Matched {len(cases)} drafts, accepted values, commits and increments at scale 2')
