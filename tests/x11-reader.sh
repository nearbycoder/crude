#!/usr/bin/env bash
# The reader and publisher each run as separate Oil programs on private Xvfb.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) host=linux-x64 ;;
    Linux-aarch64) host=linux-arm64 ;;
    *) echo "Use Linux x64 or ARM64" >&2; exit 2 ;;
esac
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
unset DISPLAY XAUTHORITY
reader=(src/{surface,utf8,json,x11,x11_reader}.oil tests/x11_reader.oil)
sample=(src/{surface,hd_font,hd,png,x11,x11_text,x11_clipboard,x11_viewport,x11_access,x11_glyphs}.oil tests/x11_desktop.oil)
printf 'Compiler %s (--checked), SHA256: ' "$OIL"
sha256sum "$OIL"
"$OIL" check --json --all --checked "${reader[@]}"
"$OIL" check --json --all --checked "${sample[@]}"
verify_reader() {
    local target=$1
    shift
    echo "Checking X11 reader on $target"
    "$OIL" build --checked "${reader[@]}" -o "$d/reader-$target" --target "$target"
    "$OIL" build --checked "${sample[@]}" -o "$d/pad-$target" --target "$target"
    timeout 80 python3 -I -B tests/x11_reader.py "$d/pad-$target" "$d/reader-$target" "$@"
}
verify_reader "$host"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    verify_reader linux-arm64 "$QEMU_AARCH64"
fi
