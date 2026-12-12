"""Optional numerical check against Rune d14c951. Pass a local Rune checkout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


OIL_CASES = """
fn zoompan_emit(n: u64) -> unit needs { stdout } { write(n); write(" ") }

fn main() -> unit needs { native, stdout } {
    let b = 41000;
    for i in range(1000) {
        let w = plus(400, times(i, 83) % 901);
        let h = plus(200, times(i, 97) % 603);
        let vw = plus(200, times(i, 151) % 701);
        let vh = plus(150, times(i, 61) % 500);
        let x = times(i, 79) % 200;
        let y = times(i, 29) % 150;
        let target = times(times(i, 1237) % 10000, 1000);
        let rw = times(i, 31) % 1440;
        let rh = times(i, 41) % 966;
        zoompan_emit(w); zoompan_emit(h); zoompan_emit(vw); zoompan_emit(vh);
        zoompan_emit(i % 25); zoompan_emit(i % 2); zoompan_emit(i % 3);
        zoompan_emit(x); zoompan_emit(y); zoompan_emit(target);
        zoompan_emit(rw); zoompan_emit(rh);

        zoompan_init(b, w, h, vw, vh, i % 2 != 0);
        zoompan_measure(b, w, h, vw, vh, i % 25);
        zoompan_limits(b, 250000, 8000000, i % 3 == 0);
        zoompan_fit(b);
        zoompan_emit(zoompan_scale(b));
        let changed = zoompan_zoom_at(b, target, zoompan_pos(x), zoompan_pos(y));
        zoompan_emit(zoompan_scale(b));
        for a in range(2) { zoompan_emit(zoompan_pan(b, a)) };
        for a in range(2) { zoompan_emit(zoompan_origin(b, a)) };
        zoompan_emit(zoompan_screen_to_world(b, 0, zoompan_pos(x)));
        zoompan_emit(zoompan_screen_to_world(b, 1, zoompan_pos(y)));
        zoompan_fit_rect(b, zoompan_pos(100), zoompan_neg(20), rw, rh);
        zoompan_emit(zoompan_scale(b));
        for a in range(2) { zoompan_emit(zoompan_pan(b, a)) };
        print("")
    }
}
"""

RUST_CHECK = """
mod geometry;
use geometry::*;
fn main() {
    for row in std::io::stdin().lines() {
        let v: Vec<f32> = row.unwrap().split_whitespace().map(|x| x.parse().unwrap()).collect();
        let g = ZoomPanGeom {
            content: [v[0], v[1]], viewport: [v[2], v[3]], padding: v[4],
            bounds: if v[5] == 0.0 { CanvasBounds::Bounded } else { CanvasBounds::Unbounded },
            grows: v[6] == 0.0, ..Default::default()
        };
        let at = [v[7], v[8]];
        let fit = g.fit_scale();
        let (s, p) = g.zoom_about(fit, [0.0, 0.0], v[9] / 1e6, at).unwrap();
        let o = g.content_rect(s, p);
        let a = g.screen_to_world(s, p, at);
        let (r, t) = g.fit_rect([100.0, -20.0, v[10], v[11]]);
        for value in [fit, s, p[0], p[1], o[0], o[1], a[0], a[1], r, t[0], t[1]] {
            print!("{value:.9} ")
        }
        println!();
    }
}
"""

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    geom = Path(sys.argv[1]) / "crates/rune-headless/src/zoom_pan/geometry.rs"
    (d / "geometry.rs").write_bytes(geom.read_bytes())
    (d / "check.rs").write_text(RUST_CHECK)
    (d / "cases.oil").write_text(OIL_CASES)
    subprocess.run(["rustc", "--edition=2024", "-A", "dead_code", d / "check.rs",
                    "-o", d / "check"], check=True)
    oil = os.environ.get("OIL", "../oil/bootstrap/seeds/oil-linux-x64")
    subprocess.run([oil, "build", "src/surface.oil", "src/zoompan.oil",
                    d / "cases.oil", "-o", d / "cases"], check=True)
    rows = subprocess.check_output([d / "cases"])
    reference = subprocess.check_output([d / "check"], input=rows).splitlines()

assert len(reference) == len(rows.splitlines()) == 1000
maxima = [0.0] * 11
for case, (line, rust) in enumerate(zip(rows.splitlines(), reference)):
    actual = list(map(int, line.split()[12:]))
    expected = list(map(float, rust.split()))
    assert len(actual) == len(expected) == len(maxima)
    for j, (ticks, value) in enumerate(zip(actual, expected)):
        scale = j in (0, 1, 8)
        diff = abs((ticks - (0 if scale else 10**12)) / 10**6 - value)
        tolerance = 0.000002 if scale else (0.003 if j in (6, 7) else 0.025)
        assert diff <= tolerance, (case, j, ticks, value, diff)
        maxima[j] = max(maxima[j], diff)
print("Maximum absolute differences over 1000 cases")
for name, diff in zip("fit scale panX panY left top worldX worldY rectScale rectX rectY".split(), maxima):
    print(f"{name} {diff:.9f}")
