#!/usr/bin/env bash
# Exercise only an authenticated private Xvfb. Never open the user's DISPLAY.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) host=linux-x64 ;;
    Linux-aarch64) host=linux-arm64 ;;
    *) echo "Use Linux x64 or ARM64" >&2; exit 2 ;;
esac
if [[ $# -gt 1 || ( $# == 1 && $1 != --headless ) ]]; then
    echo "usage: tests/x11-desktop.sh [--headless]" >&2
    exit 2
fi
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
unset DISPLAY XAUTHORITY
desktop=(src/{x11,x11_text,x11_clipboard,x11_viewport,x11_access}.oil)
check=(src/surface.oil "${desktop[@]}" tests/x11_desktop_checks.oil)
sample=(src/{surface,hd_font,hd,png}.oil "${desktop[@]}" src/x11_glyphs.oil tests/x11_desktop.oil)
printf 'Compiler %s (--checked), SHA256: ' "$OIL"
sha256sum "$OIL"
"$OIL" check --json --all --checked "${check[@]}"
"$OIL" check --json --all --checked "${sample[@]}"
live=true
if [[ ${1:-} == --headless ]]; then live=false; fi
verify_desktop() {
    local target=$1
    shift
    local app="$d/pad-$target"
    "$OIL" build --checked "${check[@]}" -o "$d/tests-$target" --target "$target"
    timeout 40 "$@" "$d/tests-$target"
    "$OIL" build --checked "${sample[@]}" -o "$app" --target "$target"
    timeout 20 "$@" "$app" --preview > "$d/$target.png"
    if [[ $target != "$host" ]]; then cmp "$d/$host.png" "$d/$target.png"; fi
    echo "Verified $target scalar round trips, edit rejection, composition, viewport and controls"
    if "$live"; then
        timeout 100 python3 -I tests/x11_desktop.py "$@" "$app"
    fi
}
verify_desktop "$host"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    verify_desktop linux-arm64 "$QEMU_AARCH64"
fi
