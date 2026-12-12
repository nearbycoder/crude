#!/usr/bin/env bash
# Exercise dispatch above the original six-bit scene index, up to the
# two-digit limit in the browser. Also test a gallery with no optional hooks.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
oil=${OIL:-../oil/bootstrap/seeds/oil-$host}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
"$oil" build tools/registry.oil -o "$d/registry" --target "$host"
reject() {
    local status=0
    "$d/registry" "$@" >"$d/out" 2>"$d/err" || status=$?
    [[ $status == 2 && ! -s $d/out ]]
}
reject
reject gallery
reject a a
reject 1test
reject bad-name
reject abcdefghijklmnopq
reject a b -- p
reject a -- u
reject scene{1..100}
"$d/registry" solo | cmp - <("$d/registry" solo -- "")

scenes=()
hooks=()
for i in {1..99}; do
    scenes+=("scene$i")
    hooks+=("")
    cat >>"$d/scenes.oil" <<EOF
fn scene${i}_scene_setup() -> unit {}
fn scene${i}_scene_paint() -> unit {}
fn scene${i}_scene_tree() -> unit {}
fn scene${i}_scene_tap(x: u64, y: u64, allowed: bool) -> result { ok($i) }
fn scene${i}_scene_key(k: bytes, allowed: bool) -> result { ok($i) }
fn scene${i}_scene_tick(ms: u64) -> bool { ms == $i }
EOF
done
hooks[64]=p
hooks[98]=thwm
cat >>"$d/scenes.oil" <<'EOF'
fn scene65_scene_pointer(p: bytes, x: u64, y: u64, allowed: bool) -> result { ok(x & 255) }
fn scene99_scene_text(s: bytes, allowed: bool) -> result { ok(len(s) & 255) }
fn scene99_scene_wheel(x: u64, y: u64, dx: u64, dy: u64, mods: u64, allowed: bool) -> result { ok(mods & 15) }
fn scene99_scene_magnify(x: u64, y: u64, delta: u64, allowed: bool) -> result { ok(delta & 255) }
fn scene99_scene_hover(x: u64, y: u64, inside: bool) -> bool { inside }
EOF
"$d/registry" "${scenes[@]}" -- "${hooks[@]}" >"$d/dispatch.oil"
cat >"$d/check.oil" <<'EOF'
fn main() -> unit needs { native } {
    ensure(gallery_count() == 99 && equal(gallery_name(98), "scene99"), "last scene");
    ensure(equal(gallery_name(99), "") && !gallery_tick(99, 100), "unknown scene");
    for i in range(99) {
        ensure(gallery_tick(i, plus(i, 1)), "wrong scene");
        ensure(gallery_has_text(i) == (i == 98), "text availability");
        ensure(gallery_has_hover(i) == (i == 98), "hover availability");
        ensure(gallery_scene_hover(i, 0, 0, true) == (i == 98), "hover dispatch");
        ensure(gallery_has_wheel(i) == (i == 98), "wheel availability");
        match gallery_scene_wheel(i, 1, 2, 3, 4, 5, true) {
            ok(n) { ensure(i == 98 && n == 5, "wrong wheel target") }
            err(e) { ensure(i != 98 && e == 2, "missing wheel target") }
        };
        match gallery_scene_magnify(i, 1, 2, 37, true) {
            ok(n) { ensure(i == 98 && n == 37, "wrong magnify target") }
            err(e) { ensure(i != 98 && e == 2, "missing magnify target") }
        };
        match gallery_scene_text(i, "hello", true) {
            ok(n) { ensure(i == 98 && n == 5, "wrong text target") }
            err(e) { ensure(i != 98 && e == 3, "missing text target") }
        };
        match gallery_scene_pointer(i, "down", 17, 0, true) {
            ok(x) { ensure(i == 64 && x == 17, "wrong pointer target") }
            err(e) { ensure(i != 64 && e == 2, "missing pointer target") }
        }
    }
}
EOF
files=(src/surface.oil "$d/scenes.oil" "$d/dispatch.oil" "$d/check.oil")
"$oil" build "${files[@]}" -o "$d/check" --target "$host"
"$d/check"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$oil" build "${files[@]}" -o "$d/arm" --target linux-arm64
    "$QEMU_AARCH64" "$d/arm"
fi
echo "Verified 99 scene targets, optional input hooks and manifest rejection"
