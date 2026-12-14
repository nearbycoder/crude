#!/usr/bin/env bash
# Cross-build and inspect Cadence without requiring Wine or a desktop.
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
if [[ -z ${CRUDE_OIL_SNAPSHOT:-} ]]; then
    tools/oil-snapshot.sh "$work/oil"
    export CRUDE_OIL_SNAPSHOT="$work/oil"
fi
tools/build-windows.sh "$work/Cadence.exe"
if tools/build-windows.sh "$work/Cadence.exe" 2>/dev/null; then exit 1; fi
python3 -IB - "$work/Cadence.exe" <<'PY'
from pathlib import Path
import struct, sys

image = Path(sys.argv[1]).read_bytes()
def u32(p):
    return struct.unpack_from("<I", image, p)[0]

pe = u32(60)
assert image[:2] == b"MZ" and image[pe:pe+6] == b"PE\0\0d\x86"
opt = pe + 24
assert image[opt:opt+2] == b"\x0b\x02" and image[opt+68:opt+70] == b"\x02\0"
sections = opt + 240
def offset(rva):
    for p in range(sections, sections + 5*40, 40):
        addr, size, start = struct.unpack_from("<III", image, p+12)
        if addr <= rva < addr + size:
            return start + rva - addr
    raise AssertionError(f"Unmapped RVA {rva}")
def string(rva):
    start = offset(rva)
    return image[start:image.index(0, start)].decode("ascii")

imports = set()
p = offset(u32(opt+120))
while u32(p):
    dll = string(u32(p+12)).split(".")[0]
    lookup, thunk = offset(u32(p)), offset(u32(p+16))
    while u32(lookup):
        assert u32(lookup) == u32(thunk)
        imports.add(dll + "_" + string(u32(lookup)+2))
        lookup += 8
        thunk += 8
    p += 20
bindings = {line.split("(")[0][3:] for line in Path("tools/windows/api.oil").read_text().splitlines()
            if line.startswith("fn ") and not line.startswith("fn win_")}
assert imports == bindings | {"KERNEL32_GetStdHandle", "KERNEL32_WriteFile", "KERNEL32_ExitProcess"}
resource = offset(u32(opt+128))
manifest = offset(u32(resource+72))
xml = image[manifest:manifest+u32(resource+76)]
assert b"Microsoft.Windows.Common-Controls" in xml and b"PerMonitorV2" in xml
print(f"Verified Windows x64 GUI, {len(imports)} imports, common controls and DPI manifest")
PY
# The stock Windows compiler must also accept the complete private driver.
boot="$CRUDE_OIL_SNAPSHOT/bootstrap"
target="$boot/targets/windows"
seed="$boot/seeds/oil-$host"
"$seed" build "$target"/{source,expressions,statements,pe,x64,main}.oil -o "$work/oil-pe"
"$work/oil-pe" check --json tools/windows/prepare.oil
"$seed" build tools/windows/prepare.oil -o "$work/prepare"
for kind in pe x64; do "$work/prepare" "$kind" "$target/$kind.oil" "$work/$kind.oil"; done
"$work/oil-pe" check --json "$target"/{source,expressions,statements}.oil "$work"/{pe,x64}.oil \
    tools/windows/target.oil "$target/main.oil"
