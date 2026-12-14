#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
source tools/oil-env.sh "$d" "$host"
if [[ -f $OIL_HOME/oil.lock ]]; then
    tools/rebuild-oil.sh "$OIL_HOME" "$d/compiler"
    if tools/rebuild-oil.sh "$OIL_HOME" "$d/compiler" 2>/dev/null; then exit 1; fi
    cmp "$OIL_HOME/bootstrap/seeds/oil-$host" "$d/compiler"
fi
for name in list console slider window studio history adaptive grapheme; do
    if [[ $host == macos-arm64 && $name == window ]]; then continue; fi
    tools/build-hd.sh "$name" "$d/$name" "$host"
    if [[ $name != window ]]; then "$d/$name" png > "$d/$name.png"; fi
    if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
        tools/build-hd.sh "$name" "$d/$name-arm" linux-arm64
        if [[ $name != window ]]; then
            "$QEMU_AARCH64" "$d/$name-arm" png | cmp - "$d/$name.png"
            if [[ -x $OIL_HOME/bootstrap/seeds/oil-macos-arm64 ]]; then
                tools/build-hd.sh "$name" "$d/$name-mac" macos-arm64
            fi
        fi
    fi
done
python3 -B - "$d" <<'PY'
from pathlib import Path
import os
import struct
import sys

sizes = dict(list=(960, 768), console=(1488, 960), slider=(992, 736), studio=(992, 824),
             history=(1120, 960), adaptive=(992, 736), grapheme=(992, 736))
for name, size in sizes.items():
    png = (Path(sys.argv[1]) / (name + ".png")).read_bytes()
    assert struct.unpack(">II", png[16:24]) == size, name

# Oil's own adapter checks Mach-O layout and signatures before running
# the ARM64 code with Linux system calls. This is separate from a Mac run.
work = Path(sys.argv[1])
if (work / "console-mac").exists():
    sys.path.insert(0, str(Path(os.environ["OIL_HOME"]) / "bootstrap/targets/macos"))
    from verify_shared import execute
    for name in sizes:
        image = (work / (name + "-mac")).read_bytes()
        result = execute(work, [os.environ["QEMU_AARCH64"]], image, ("png",), pixels=True)
        result.check_returncode()
        assert result.stdout == (work / (name + ".png")).read_bytes(), name
    print("Matched seven Apple silicon frames using Oil's Linux adapter under QEMU")
PY
"$d/list" tree down enter up | cmp - tests/list.json
"$d/console" tree | cmp - tests/default.json
"$d/slider" tree right right right tab pageup tab right tab left | cmp - tests/slider-tree.json
echo "Verified standalone 2x examples and logical coordinates"
