#!/usr/bin/env bash
# Optional differential check against Rune d14c951. No Cargo build or network.
set -euo pipefail
cd "$(dirname "$0")/.."
ref=$(realpath "${1:?supply a Rune checkout}")
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cat >"$d/check.rs" <<RUST
extern crate self as rune;
#[path = "$ref/crates/rune-core/src/machine.rs"] pub mod machine;
#[path = "$ref/crates/rune-headless/src/sheet.rs"] pub mod sheet;
use sheet::*;
fn main() {
    let metrics = SheetMetrics::new((390., 844.), [59., 0., 34., 0.], 0.);
    for i in 0..8192 {
        let mut s = SheetState::with_config(SheetConfig::default().dismissible(i & 2 == 0));
        let start = if i & 1 == 0 { SheetDetent::Medium } else { SheetDetent::Large };
        drop(s.open_at(start));
        let h = start.height(metrics, s.config());
        let dy = (((i % 4096) / 16) * 4 - 364) as f32;
        let t = if i & 4 == 0 { 0.05 } else { 1.0 };
        let pause = if i & 8 == 0 { 0.01 } else { 0.5 };
        drop(s.step(SheetEvent::DragStart { metrics, now: 0. }));
        if i >= 4096 {
            let first = (i % 13 * 28 - 130) as f32;
            drop(s.step(SheetEvent::DragMove { dy: first, metrics, now: t / 2. }));
        }
        drop(s.step(SheetEvent::DragMove { dy, metrics, now: t }));
        let pos = (h - s.visual_drag_dy(metrics)) * 100.;
        let scrim = s.scrim_opacity(metrics) * 1000.;
        let effects = s.step(SheetEvent::DragEnd { dy, metrics, now: t + pause });
        let mut bits = 0;
        for effect in effects {
            bits |= match effect {
                SheetEffect::Opened(_) => 1, SheetEffect::Dismissed => 2,
                SheetEffect::DetentChanged(_) => 4, SheetEffect::Snapped(_) => 8,
            };
        }
        println!("{pos:.3} {scrim:.3} {bits} {}", s.detent() as u8);
    }
}
RUST
rustc --edition=2024 "$d/check.rs" -o "$d/ref"
"$d/ref" >"$d/expected"
cat >"$d/check.oil" <<'OIL'
fn main() -> unit needs { native, stdout } {
    for i in range(8192) {
        sheet_init(41000, 1);
        sheet_policy(41000, (i & 2) == 0, true, true);
        sheet_layout(41000, 844, 59, 34, 0, 0, 0);
        let opened = sheet_open_at(41000, 0, i & 1, true);
        let start = sheet_grab(41000, 364, false, true);
        let y = times((i % 4096) / 16, 4);
        let t = if (i & 4) == 0 { 50 } else { 1000 };
        if i >= 4096 {
            let half = sheet_tick(41000, t / 2);
            let first = sheet_drag(41000, plus(234, times(i % 13, 28)), false, true);
        };
        let tick = sheet_tick(41000, t);
        let moved = sheet_drag(41000, y, false, true);
        write(sheet_position(41000));
        write(" ");
        write(sheet_scrim(41000));
        write(" ");
        let pause = sheet_tick(41000, plus(t, if (i & 8) == 0 { 10 } else { 500 }));
        match sheet_drag(41000, y, true, true) {
            ok(e) { write(e) }
            err(code) { let failed = fault("release", code); }
        };
        write(" ");
        print(sheet_detent(41000))
    }
}
OIL
"${OIL:-../oil/bootstrap/seeds/oil-linux-x64}" build src/surface.oil src/sheet.oil "$d/check.oil" -o "$d/check"
"$d/check" >"$d/actual"
paste "$d/expected" "$d/actual" | awk '
    function abs(x) {return x < 0 ? -x : x}
    NF != 8 || abs($1-$5)>1.01 || abs($2-$6)>1.01 || $3!=$7 || $4!=$8 {
        if (++errors <= 5) print "Mismatch", NR, $0
    }
    END {
        if (errors || NR!=8192) exit 1
        print NR, "releases matched with position within 0.0101 pt and opacity within 0.00101"
    }'
