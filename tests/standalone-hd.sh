#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
for name in list console slider window studio history adaptive grapheme; do
    tools/build-hd.sh "$name" "$d/$name" "$host"
    if [[ $name != window ]]; then "$d/$name" png > "$d/$name.png"; fi
    if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
        tools/build-hd.sh "$name" "$d/$name-arm" linux-arm64
        if [[ $name != window ]]; then
            "$QEMU_AARCH64" "$d/$name-arm" png | cmp - "$d/$name.png"
        fi
    fi
done
python3 - "$d" <<'PY'
from pathlib import Path
import struct
import sys

sizes = dict(list=(960, 768), console=(1488, 960), slider=(992, 736), studio=(992, 824),
             history=(1120, 960), adaptive=(992, 736), grapheme=(992, 736))
for name, size in sizes.items():
    png = (Path(sys.argv[1]) / (name + ".png")).read_bytes()
    assert struct.unpack(">II", png[16:24]) == size, name
PY
"$d/list" tree down enter up | cmp - tests/list.json
"$d/console" tree | cmp - tests/default.json
"$d/slider" tree right right right tab pageup tab right tab left | cmp - tests/slider-tree.json
echo "Verified standalone 2x examples and logical coordinates"
