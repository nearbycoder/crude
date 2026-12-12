#!/usr/bin/env bash
# Optional standalone comparison against Rune at d14c951. No Cargo build.
set -euo pipefail
ref=$(cd "${1:?pass the Rune checkout path}" && pwd)
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cat >"$d/reference.rs" <<EOF
#[path = "$ref/crates/rune-headless/src/grip.rs"] mod grip;
#[path = "$ref/crates/rune-kit-core/src/shell/reorder.rs"] mod reorder;
use reorder::{Reorder, ReorderLanding};
fn main() {
    for mode in [ReorderLanding::Nearest, ReorderLanding::HalfRow] {
        for from in 0..3 {
            for dx in [-81., -80., 0., 80., 81.] {
                for dy in -80..=80 {
                    let mut r = Reorder::new().gap(2.).landing(mode).cancel_outside_x(80.);
                    r.press(from, [100., 100.]);
                    r.follow(from, 3, dx, dy as f32, 24.);
                    println!("{} {} {} {} {}", r.dragging().is_some() as u8,
                        r.target().map(|i| i + 1).unwrap_or(512),
                        100. + r.shift(0), 100. + r.shift(1), 100. + r.shift(2));
                }
            }
        }
    }
}
EOF
rustc --edition 2024 -A dead_code "$d/reference.rs" -o "$d/reference"
"$d/reference" >"$d/want"
cat >"$d/check.oil" <<'EOF'
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    for mode in range(2) {
        sidebar_init(b, 4, 26, mode == 1, 80);
        sidebar_add(b, "Places", true);
        for i in range(3) { sidebar_add(b, "Row", false) };
        for from in range(3) {
            for k in range(5) {
                let x = if k == 2 { 100 } else { if k < 2 { plus(19, k) } else { plus(177, k) } };
                for j in range(161) {
                    let down = sidebar_press(b, plus(from, 1), 100, 100, true);
                    let drag = sidebar_drag(b, "move", x, plus(20, j), true);
                    write(if sidebar_lifted(b) { "1 " } else { "0 " });
                    write(sidebar_target(b));
                    for slot in range(3) { write(" "); write(sidebar_shifted(b, plus(slot, 1), 100)) };
                    print("")
                }
            }
        }
    }
}
EOF
"${OIL:-../oil/bootstrap/seeds/oil-linux-x64}" build src/{surface,text,png,ui,widgets,list,slider,editor,sidebar}.oil "$d/check.oil" -o "$d/check"
"$d/check" | cmp "$d/want" -
echo "Matched $(wc -l <"$d/want") Rune drag samples"
