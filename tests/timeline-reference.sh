#!/usr/bin/env bash
# Optional differential test. Supply a Rune checkout at d14c951.
set -euo pipefail
r=$(realpath "${1:?pass the path to the Rune repository}/crates/rune-kit-core/src/timeline")
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
for module in math types transaction; do ln -s "$r/$module.rs" "$d/"; done
cat >"$d/reference.rs" <<'RS'
// The only Rune dependency in types.rs is the unused clip color field.
extern crate self as rune;
pub type Color = u32;
mod math;
mod types;
mod transaction;
use math::*;
use types::*;
use transaction::*;
fn main() {
    let tracks = [TimelineTrack::new("t", "Track")];
    let clips = [TimelineClip::new("a","t",20,40).source_in(10).source_length(120),
                 TimelineClip::new("b","t",110,30)];
    let candidates = [
        SnapCandidate { frame:0, source:SnapSource::Playhead },
        SnapCandidate { frame:100, source:SnapSource::Marker("m".into()) },
        SnapCandidate { frame:110, source:SnapSource::ClipStart("b".into()) },
        SnapCandidate { frame:140, source:SnapSource::ClipEnd("b".into()) }
    ];
    for p in [0.25, 0.5, 1., 2., 4., 8., 16., 32., 64.] {
        let major = ruler_major_step_frames(p, 24.);
        let minor = ruler_minor_step_frames(major, p);
        let ticks = compute_ruler_ticks(25., p, 780., 24.);
        println!("{major} {minor} {} {}", ticks[0].frame, ticks.len());
        for kind in [
            TimelineDragKind::Move { clip_id:"a".into(), target_track_id:"t".into() },
            TimelineDragKind::TrimStart { clip_id:"a".into(), ripple:false },
            TimelineDragKind::TrimEnd { clip_id:"a".into(), ripple:true }
        ] {
            for dx in -80..=200 {
                let v = compute_drag_preview(&PreviewInput {
                    tracks:&tracks, clips:&clips, kind:&kind, raw_delta_f64:dx as f64/p,
                    px_per_frame:p, snap:SnapConfig::default().snap_to_grid(false),
                    snap_candidates:&candidates, alt_bypass:false, ripple_scope:RippleScope::ActiveTrack
                }, None).unwrap();
                let next = v.ripple_diffs.first().map_or(110, |d| d.after_start);
                let d = &v.primary_diff;
                println!("{} {} {} {} {} {} {}", v.raw_delta+100000000, v.delta+100000000,
                    v.is_valid() as u8, d.after_start.max(0), d.after_duration.max(0),
                    d.after_source_in.max(0), next.max(0));
            }
        }
    }
}
RS
cat >"$d/check.oil" <<'OIL'
fn main() -> unit needs { native, stdout } {
    let b = 41000;
    ensure(timeline_init(b, 100, 1, 1, 780, 100, 24), "init");
    let t = timeline_add_track(b, 50, 0);
    let a = timeline_add_clip(b, 0, 20, 40, 10, 120, 1, false);
    let other = timeline_add_clip(b, 0, 110, 30, 0, 0, 1, false);
    ensure(timeline_marker(b, 100), "marker");
    timeline_put(b, 30, 0);
    for i in range(9) {
        let p = fold k in range(i) with scale = 2500 { times(scale, 2) };
        timeline_zoom(b, p, 0);
        timeline_scroll(b, times(25, p), 0);
        let major = timeline_major(p, 24);
        let minor = timeline_minor(major, p);
        let first = timeline_first(b, minor);
        write(major); write(" "); write(minor); write(" "); write(first); write(" "); print(timeline_ticks(b, first, minor));
        for m in range(3) {
            timeline_put(b, 8, if m == 2 { 1 } else { 0 });
            timeline_begin(b, plus(m, 1), a, 0, 0);
            for j in range(281) {
                timeline_preview(b, timeline_px(distance(j, 80)), j < 80, 0, false);
                let v = timeline_view(b, a);
                write(cell(41031)); write(" "); write(cell(41028)); write(" ");
                write(if cell(41024) == 0 { 1 } else { 0 }); write(" ");
                write(timeline_start(v)); write(" "); write(timeline_get(v, 2)); write(" ");
                write(timeline_get(v, 3)); write(" "); print(timeline_start(timeline_view(b, other)))
            };
            timeline_finish(b, true)
        }
    }
}
OIL
rustc --edition=2024 -A dead_code "$d/reference.rs" -o "$d/ref"
"${OIL:-../oil/bootstrap/seeds/oil-linux-x64}" build src/{surface,text,png,ui,widgets,list,slider,timeline}.oil "$d/check.oil" -o "$d/model"
"$d/ref" >"$d/expected"
"$d/model" >"$d/actual"
diff -u "$d/expected" "$d/actual"
echo "Matched Rune ruler samples and 7587 drag previews"
