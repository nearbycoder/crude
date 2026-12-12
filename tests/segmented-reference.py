#!/usr/bin/env python3
"""Compare selection, roving, paging, timing and fade stops with Rune d14c951."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile


def segmented_extract(path, start, end):
    source = path.read_text()
    i = source.index(start)
    return source[i:source.index(end, i) + len(end)]


def segmented_reference(rune):
    head = rune / "crates/rune-headless/src"
    scroll = rune / "crates/rune-kit-core/src/scroll_overflow.rs"
    motion = rune / "crates/rune-motion/src/tokens.rs"
    snap = segmented_extract(motion, "pub const SNAP:", ",").partition("Spring::new(")[2].rstrip(",")
    gradient = segmented_extract(scroll, "linear_gradient(angle, [", "])").partition(", ")[2][:-1]
    # The reduced-motion case settles before the next press, so aim is None.
    page = segmented_extract(scroll, "let page = (at.viewport", "max);")
    return "\n".join([
        segmented_extract(head / "list_nav.rs", "pub enum NavStep {", "\n}"),
        segmented_extract(head / "roving.rs", "fn resolve_step(", "\n}"),
        segmented_extract(head / "segmented.rs", "pub fn next_selected(", "\n    }"),
        "#[derive(Clone, Copy)] struct ScrollPos { offset:[f32;2], max:[f32;2], viewport:[f32;2] }",
        segmented_extract(scroll, "fn hidden_edges(", "\n}"),
        segmented_extract(scroll, "const SHOW_PAST:", ";"),
        segmented_extract(scroll, "const WIDTH:", ";"),
        segmented_extract(head / "tooltip.rs", "pub const DEFAULT_TOOLTIP_OPEN_DELAY:", ";"),
        f"const SNAP_SECONDS: f64 = {snap};",
        "const STOPS: [(f32,f32);3] = " + gradient.replace("look.fill", "1.0").replace("clear", "0.0") + ";",
        "fn segmented_page(at: ScrollPos, end: bool) -> f32 { let chevron = WIDTH;",
        page.replace("self.aim.get().unwrap_or(at.offset[0])", "at.offset[0]"),
        "to }",
        RUST,
    ])


RUST = """
fn main() {
    for cur in [None, Some(0), Some(1), Some(2)] {
        for i in 0..3 {
            for allow in [false, true] {
                println!("{}", next_selected(cur, i, allow).unwrap_or(512));
            }
        }
    }
    for mask in 0..32 {
        for wrap in [false, true] {
            for cur in 0..5 {
                let disabled = |i| mask & (1 << i) != 0;
                if disabled(cur) { continue }
                for step in [NavStep::Up, NavStep::Down, NavStep::Home, NavStep::End,
                             NavStep::PageUp(10), NavStep::PageDown(10)] {
                    println!("{}", resolve_step(Some(cur), step, 5, wrap, &disabled).unwrap());
                }
            }
        }
    }
    for w in [80., 100., 112., 300., 448.] {
        let mut at = ScrollPos { offset:[0.,0.], max:[1000.-w,0.], viewport:[w,28.] };
        for end in [true, false] {
            for _ in 0..25 {
                let [l, r] = hidden_edges(at);
                println!("{} {} {}", at.offset[0], (l > SHOW_PAST) as u8, (r > SHOW_PAST) as u8);
                at.offset[0] = segmented_page(at, end);
            }
        }
    }
    println!("{} {}", DEFAULT_TOOLTIP_OPEN_DELAY * 1000., SNAP_SECONDS * 1000.);
    // Quantize Rune's stops to whole columns and sample over Crude mint.
    assert_eq!([STOPS[0].1, STOPS[1].1, STOPS[2].1], [1., 1., 0.]);
    let fade = (WIDTH * (STOPS[2].0 - STOPS[1].0)).round() as u32;
    for rtl in [false, true] {
        for col in 0..WIDTH as u32 {
            let alpha = (if rtl { WIDTH as u32 - 1 - col } else { col }).min(fade);
            let mix = |a: u32, b: u32| (a * (fade - alpha) + b * alpha) / fade;
            println!("{}", (mix(127,22) << 16) | (mix(229,29) << 8) | mix(194,40));
        }
    }
}
"""

OIL = """
fn main() -> unit needs { native, stdout } {
    for cur in range(4) {
        for i in range(3) {
            for allow in range(2) {
                print(segmented_next_selected(if cur == 0 { 512 } else { minus(cur, 1) }, i, allow != 0))
            }
        }
    };
    let b = 41000;
    surface(496, 368, 0);
    for mask in range(32) {
        for wrap in range(2) {
            segmented_init(b, 5, "tabs", false);
            segmented_options(b, "horizontal", false, wrap != 0, true, false);
            let rest = fold k in range(5) with bits = mask {
                segmented_add(b, "x", "", "", false, bits & 1 != 0);
                bits / 2
            };
            segmented_layout(b, 0, 0, 480, 30, 0);
            for i in range(5) {
                if !segmented_disabled(b, i) {
                    segmented_focus(b, i);
                    for k in range(6) {
                        print(segmented_seek(b, k == 0 || k == 3 || k == 4, k == 2 || k == 3, k >= 4))
                    }
                }
            }
        }
    };
    for k in range(5) {
        let w = if k == 0 { 80 } else { if k == 1 { 100 } else { if k == 2 { 112 } else { if k == 3 { 300 } else { 448 } } } };
        segmented_init(b, 10, "tabs", false);
        for i in range(10) { segmented_add(b, "x", "", "", false, false) };
        segmented_layout(b, 0, 0, w, 28, 100);
        for way in range(2) {
            for j in range(25) {
                write(segmented_offset(b)); write(" ");
                write(segmented_flag(segmented_chevron(b, false))); write(" ");
                print(segmented_flag(segmented_chevron(b, true)));
                let action = segmented_page(b, way == 0, true);
            }
        }
    };
    write(segmented_delay()); write(" "); print(segmented_duration());
    for rtl in range(2) {
        segmented_init(b, 2, "tabs", false);
        segmented_options(b, "horizontal", rtl == 1, true, true, false);
        segmented_add(b, "A", "", "", true, false);
        segmented_add(b, "B", "", "", false, false);
        segmented_layout(b, 0, 0, 160, 36, 200);
        segmented_paint(b, false);
        for col in range(28) { print(cell(pixel_index(plus(if rtl == 1 { 0 } else { 132 }, col), 10))) }
    }
}
"""


def segmented_compare(rune, directory):
    root = Path(__file__).resolve().parents[1]
    rust = directory / "reference.rs"
    oil = directory / "compare.oil"
    rust.write_text(segmented_reference(rune))
    oil.write_text(OIL)
    reference = directory / "reference"
    compare = directory / "compare"
    lib = ["surface", "text", "png", "ui", "widgets", "list", "slider", "segmented"]
    subprocess.run(["rustc", rust, "-o", reference], check=True)
    subprocess.run([os.environ.get("OIL", "oil"), "build", *[f"src/{name}.oil" for name in lib],
                    oil, "-o", compare], cwd=root, check=True)
    expected = subprocess.check_output([reference]).splitlines()
    actual = subprocess.check_output([compare]).splitlines()
    if len(expected) != 1291 or len(actual) != len(expected):
        raise SystemExit(f"Unexpected row counts Rust={len(expected)} Oil={len(actual)}")
    for i, (want, got) in enumerate(zip(expected, actual), 1):
        if want != got:
            raise SystemExit(f"Row {i} Rust={want!r} Oil={got!r}")
    print("Matched 24 selections, 960 roving steps, 250 paging samples, two timing tokens and 56 fade columns")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to a Rune checkout at d14c951")
    with tempfile.TemporaryDirectory() as tmp:
        segmented_compare(Path(sys.argv[1]), Path(tmp))
