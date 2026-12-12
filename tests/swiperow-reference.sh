#!/usr/bin/env bash
# Optional differential check. Compile the two unmodified Rune modules in
# isolation with rustc, without Cargo, network access or checkout writes.
set -euo pipefail
ref=${1:?pass the Rune checkout at d14c951}
ref=$(cd "$ref" && pwd)
cd "$(dirname "$0")/.."
oil=${OIL:-../oil/bootstrap/seeds/oil-linux-x64}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cp "$ref/crates/rune-core/src/machine.rs" "$d/"
cp "$ref/crates/rune-headless/src/swipe_row.rs" "$d/"
cat > "$d/reference.rs" <<'RS'
extern crate self as rune;
mod machine;
mod swipe_row;
use swipe_row::*;

fn swiperow_side(s: SwipeSide) -> u32 {
    match s { SwipeSide::Leading => 1, SwipeSide::Trailing => 2 }
}

fn swiperow_dump(s: &SwipeState<u32>, fx: machine::Effects<SwipeEffect<u32>>) {
    let phase = if s.is_dragging(&1) { 1 } else if s.is_open(&1) { 2 } else { 0 };
    print!("{} {} {}", phase, 131072 + s.offset_for(&1) as i32,
           s.armed_side(&1).map_or(0, swiperow_side));
    for e in fx {
        let (kind, id, side) = match e {
            SwipeEffect::Opened { id, side } => (1, id, swiperow_side(side)),
            SwipeEffect::Closed(id) => (2, id, 0),
            SwipeEffect::FullSwipeArmed { id, side } => (3, id, swiperow_side(side)),
            SwipeEffect::FullSwipeDisarmed { id, side } => (4, id, swiperow_side(side)),
            SwipeEffect::Committed { id, side } => (5, id, swiperow_side(side)),
            _ => panic!("unexpected menu effect"),
        };
        print!(" {kind} {id} {side}");
    }
    println!();
}
fn main() {
    for k in 0..32 {
        let w = if k & 1 == 1 { 360. } else { 456. };
        let rtl = k & 2 == 2;
        let left = k & 4 == 4;
        let n = if k & 8 == 8 { 3 } else { 1 };
        let fast = k & 16 == 16;
        for i in 0..481 {
            let mut s = SwipeState::<u32>::new();
            let bounds = SwipeRowBounds::new(w, n, 2, s.config());
            drop(s.step(SwipeEvent::DragStart { id: 1, bounds, now: 0. }));
            let logical_dx = if left ^ rtl { -(i as f32) } else { i as f32 };
            let fx = s.step(SwipeEvent::DragMove {
                id: 1, logical_dx, bounds, now: if fast { 0.05 } else { 0.5 }
            });
            swiperow_dump(&s, fx);
            let fx = s.step(SwipeEvent::DragEnd {
                id: 1, logical_dx, bounds, now: if fast { 0.07 } else { 0.8 }
            });
            swiperow_dump(&s, fx);
        }
    }
}
RS
cat > "$d/compare.oil" <<'OIL'
fn swiperow_dump(b: u64) -> unit needs { native, stdout } {
    write(swiperow_phase(b)); write(" ");
    write(swiperow_offset(b, 1, false)); write(" "); write(swiperow_armed(b));
    for i in range(swiperow_effects(b)) {
        let p = swiperow_effect(b, i);
        for k in range(3) { write(" "); write(cell(plus(p, k))) }
    };
    print("")
}
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    for k in range(32) {
        let w = if k & 1 == 1 { 360 } else { 456 };
        let rtl = k & 2 == 2;
        let sign = k & 4 == 4;
        let n = if k & 8 == 8 { 3 } else { 1 };
        let fast = k & 16 == 16;
        for i in range(481) {
            swiperow_init(b);
            let start = swiperow_start(b, 1, 512, 0, rtl, w, n, 2, 3, true);
            let x = if sign { minus(512, i) } else { plus(512, i) };
            let moved = swiperow_drag(b, 1, x, if fast { 50 } else { 500 }, false, true);
            swiperow_dump(b);
            let end = swiperow_drag(b, 1, x, if fast { 70 } else { 800 }, true, true);
            swiperow_dump(b)
        }
    }
}
OIL
rustc --edition 2024 -A dead_code "$d/reference.rs" -o "$d/reference"
"$oil" build src/surface.oil src/swiperow.oil "$d/compare.oil" -o "$d/compare"
"$d/reference" > "$d/expected"
"$d/compare" > "$d/actual"
cmp "$d/expected" "$d/actual"
echo "Matched $(wc -l < "$d/actual") swipe samples"
