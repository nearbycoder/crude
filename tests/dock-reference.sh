#!/usr/bin/env bash
# Optional differential check. Pass the root of the Rune reference checkout.
set -euo pipefail
reference=$(cd "${1:?expected Rune checkout}/crates/rune-headless/src" && pwd)
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
oil=${OIL:-../oil/bootstrap/seeds/oil-$host}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
mkdir "$d/dock"
cp "$reference/dock.rs" "$d/"
cp "$reference/dock/zone.rs" "$d/dock/"

# Each step emits its outcome, maximized pane, then every node in preorder.
# The last two probes per point cover leaf and outer-band hit testing.
cat > "$d/probe.rs" <<'RUST'
#![allow(dead_code, unused_imports)]
mod dock;
use dock::*;
fn edge(i: u64) -> DockEdge {
    use DockEdge::*;
    [Left, Right, Top, Bottom, Center][i as usize - 1]
}
fn main() {
    let mut m = DockLayout::<u64>::empty();
    for i in 0u64..400 {
        let id = 1 + (i * 19 + i * i / 11) % 7;
        let dest = if i < 7 || i % 5 == 0 {
            0
        } else {
            1 + (i * i + 5 * i + 3) % 8
        };
        let e = edge(1 + (i * 7 + i / 8) % 5);
        let r = ((i * 7919) % 11000) as f32 / 10000.;
        if i % 13 == 0 {
            m.maximize(id);
        }
        if i % 17 == 0 {
            m.remove(&id);
        }
        let action = if dest == 0 {
            m.dock_at_root(id, e, r)
        } else {
            m.dock_at_leaf(id, &dest, e, r)
        };
        let code = match action {
            DockOutcome::Inserted => 1,
            DockOutcome::Moved => 2,
            DockOutcome::Swapped => 3,
            DockOutcome::Replaced { .. } => 4,
            DockOutcome::NoOp => 0,
            DockOutcome::TargetNotFound(_) => 12,
        };
        print!("{} {}", code, m.maximized().unwrap_or(&0));
        fn dump(n: &DockNode<u64>) {
            match n {
                DockNode::Leaf(id) => print!(" 0 {}", id),
                DockNode::Split {
                    axis,
                    ratio,
                    first,
                    second,
                } => {
                    print!(
                        " {} {}",
                        if *axis == DockAxis::Horizontal { 1 } else { 2 },
                        (ratio * 10000.).round() as u64
                    );
                    dump(first);
                    dump(second);
                }
            }
        }
        if let Some(n) = m.root() {
            dump(n)
        }
        println!();
    }
    for i in 0..=66 {
        for j in 0..=34 {
            for zone in [
                hit_test_leaf(i as f32, j as f32, 64., 32., 0.25),
                hit_test_outer_edge(i as f32, j as f32, 64., 32., 8.),
            ] {
                println!("{}", (1..=5).find(|&k| Some(edge(k)) == zone).unwrap_or(0));
            }
        }
    }
}
RUST
cat > "$d/probe.oil" <<'OIL'
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    ensure(dock_init(b, 768, 0, 0, 2000, 2000, 0, 1, 1), "probe");
    for i in range(400) {
        let id = plus(1, plus(times(i, 19), times(i, i) / 11) % 7);
        let dest = if i < 7 || i % 5 == 0 { 0 } else { plus(1, plus(plus(times(i, i), times(5, i)), 3) % 8) };
        let e = plus(1, plus(times(i, 7), i / 8) % 5);
        let r = times(i, 7919) % 11000;
        if i % 13 == 0 { let ignore = dock_view(b, id, 0); };
        if i % 17 == 0 { let ignore = dock_remove(b, id); };
        let panel_id = if dock_find(b, id) == 0 { id } else { 0 };
        match dock_at(b, id, panel_id, dest, e, r) {
            ok(code) { write(code) }
            err(reason) { write(plus(10, reason)) }
        };
        write(" ");
        write(dock_get(b, 8));
        for j in range(dock_nodes(b)) {
            let n = dock_node(b, j);
            write(" ");
            write(dock_kind(n));
            write(" ");
            write(dock_id(n))
        };
        print("")
    };
    for x in range(67) {
        for y in range(35) {
            print(dock_zone(x, y, 64, 32, 2500, false));
            print(dock_zone(x, y, 64, 32, 8, true))
        }
    }
}
OIL
rustc --edition=2024 "$d/probe.rs" -o "$d/rust"
"$d/rust" > "$d/expected"
"$oil" build src/{surface,dock}.oil "$d/probe.oil" -o "$d/model" --target "$host"
"$d/model" > "$d/actual"
diff -u "$d/expected" "$d/actual"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$oil" build src/{surface,dock}.oil "$d/probe.oil" -o "$d/arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/arm" | diff -u "$d/expected" -
fi
echo "Matched Rune on 400 docking operations and 4690 zone checks"
