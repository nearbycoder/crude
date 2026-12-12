"""Optional numerical comparison against a local Rune d14c951 checkout."""

import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory


def section(source, begin, end):
    start = source.index(begin)
    return source[start:source.index(end, start)]


def rust_driver(checkout):
    # Compile the pure specification directly, without building the GUI crates.
    slider = checkout / "crates/rune-headless/src/slider"
    common = (slider / "mod.rs").read_text()
    pair = (slider / "range.rs").read_text()
    return "".join([
        "use std::ops::RangeInclusive;\n",
        section(common, "pub fn normalize_range", "pub(super) fn pointer_frac").replace("pub(super) ", ""),
        section(common, "macro_rules! slider_spec_range_methods", "pub(super) use slider_spec_range_methods"),
        section(pair, "/// Identifies which handle", "/// Type-erased change"),
        section(pair, "/// Normalized range", "#[allow(clippy::too_many_arguments)]"),
        """
mod slider { pub(crate) use super::value_to_fraction; }
fn show(v: f32) {
    println!("{}", 1000000000000_i64 + (f64::from(v) * 1e6).round() as i64);
}
fn main() {
    let a: Vec<f32> = std::env::args().skip(1).map(|s| s.parse().unwrap()).collect();
    let s = RangeSliderSpec::new(a[0], a[1], a[2]..=a[3], a[4], a[5], 20., 220.);
    for h in [RangeHandle::Low, RangeHandle::High] {
        let (l, u) = s.bounds(h, s.low, s.high);
        show(h.pick(s.low, s.high));
        show(l as f32);
        show(u as f32);
        for i in 0..=32 { show(s.value_from_frac(i as f32 / 32., l, u)); }
        for k in [-10, -1, 1, 10] { show(s.step_by(h, s.low, s.high, k)); }
        for end in [false, true] { show(s.limit_for(h, s.low, s.high, end)); }
        for v in [-99., -0.125, 0.625, 2.875, 99.] {
            show(s.value_from_a11y(h, s.low, s.high, v));
        }
    }
}
"""])


OIL_DRIVER = """
fn rangepair_try(h: u64, action: bytes, target: bytes) -> unit needs { native, stdout } {
    let initial = rangepair_value(41000, h);
    match rangepair_action(41000, h, action, target, true) {
        ok(index) { print(rangepair_value(41000, index)) }
        err(code) { let stopped = fault("unexpected range error", code); }
    };
    set_cell(plus(41000, h), initial)
}
fn main() -> unit needs { native, stdout, args } {
    rangepair_init(41000, arg(0), arg(1), arg(2), arg(3), arg(4), arg(5));
    for h in range(2) {
        print(rangepair_value(41000, h));
        print(rangepair_min(41000, h));
        print(rangepair_max(41000, h));
        for j in range(33) {
            print(rangepair_from_fraction(41000, h, plus(fixed_zero(), times(j, 31250))))
        };
        rangepair_try(h, "pagedown", "");
        rangepair_try(h, "down", "");
        rangepair_try(h, "up", "");
        rangepair_try(h, "pageup", "");
        rangepair_try(h, "home", "");
        rangepair_try(h, "end", "");
        rangepair_try(h, "set", "-99");
        rangepair_try(h, "set", "-0.125");
        rangepair_try(h, "set", "0.625");
        rangepair_try(h, "set", "2.875");
        rangepair_try(h, "set", "99")
    }
}
"""


def cases():
    yield 48, 52, 0, 100, 5, 10
    yield 20, 80, 0, 100, 10, 10
    yield "NaN", "NaN", 0, 1, 0, 0
    yield "inf", "-inf", 0, 10, 0, 2
    yield 5, 2, 5, 2, -1, 5
    yield 1, 2, 1, "inf", 0, "NaN"
    yield -2.5, 2, -4, 4, 0.125, 0.5
    # Binary fractions, with continuous span/20 also exactly representable.
    rng = random.Random(128)
    for _ in range(300):
        lo = rng.randint(-32, 0) / 4
        hi = rng.randint(0, 32) / 4
        step = rng.choice([0, 0.125, 0.25, 0.75, 1.5, 2, 3, 7, 25])
        if not step:
            hi = lo + 10
        yield rng.randint(-32, 32) / 4, rng.randint(-32, 32) / 4, lo, hi, step, rng.randint(-8, 40) / 8


def compare(work, checkout):
    (work / "ref.rs").write_text(rust_driver(checkout))
    subprocess.run(["rustc", "--edition=2024", work / "ref.rs", "-o", work / "ref"], check=True)
    (work / "driver.oil").write_text(OIL_DRIVER)
    fixed = Path(os.environ["OIL_HOME"]) / "bootstrap/lib/fixed"
    lib = [f"src/{name}.oil" for name in "surface text png ui widgets list slider".split()]
    subprocess.run([os.environ["OIL"], "build", *lib, fixed / "fixed.oil", fixed / "decimal.oil",
                    "src/rangepair.oil", work / "driver.oil", "-o", work / "driver"], check=True)
    count = 0
    for case in cases():
        expected, actual = [
            subprocess.check_output([work / exe, *map(str, case)]).splitlines()
            for exe in ("ref", "driver")
        ]
        if len(expected) != 94 or len(actual) != 94:
            raise AssertionError((case, len(expected), len(actual)))
        for index, (x, y) in enumerate(zip(expected, actual)):
            if x != y:
                raise AssertionError((case, index, x, y))
        count += len(actual)
    print(f"Matched {count} numeric results from Rune RangeSliderSpec")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        compare(Path(directory), Path(sys.argv[1]))
