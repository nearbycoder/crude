#!/usr/bin/env bash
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
unit=(src/surface.oil src/semantics.oil tests/semantics.oil)
studio=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/slider.oil src/semantics.oil examples/semantics.oil examples/studio.oil)

reject() {
    local status=0
    "$@" >"$d/partial" 2>"$d/error" || status=$?
    if [[ $status != 2 || -s $d/partial ]]; then
        echo "Expected rejection before output from $*" >&2
        exit 1
    fi
}

verify_target() {
    local target=$1 dir="$d/$1"
    shift
    mkdir "$dir"
    "$oil" build "${unit[@]}" -o "$dir/unit" --target "$target"
    "$oil" build "${studio[@]}" -o "$dir/studio" --target "$target"
    local -a test_cmd=("$@" "$dir/unit") demo=("$@" "$dir/studio")
    "${test_cmd[@]}" >"$dir/escaped.json"
    for bad in capacity outside generation full duplicate-id duplicate-key zero-id role state selection bounds step grid value wrong-range; do
        reject "${test_cmd[@]}" "$bad"
    done
    for bad in '' $'\x80' $'\xc0\xaf' $'\xc2' $'\xe0\x9f\x80' $'\xed\xa0\x80' $'\xf0\x8f\x80\x80' $'\xf4\x90\x80\x80' $'\xf5\x80\x80\x80' $'\xc2a'; do
        reject "${test_cmd[@]}" key "$bad"
        reject "${test_cmd[@]}" name "$bad"
    done
    "${test_cmd[@]}" key "$(printf '%063d' 1)"
    "${test_cmd[@]}" name "$(printf '%0127d' 1)"
    reject "${test_cmd[@]}" key "$(printf '%064d' 1)"
    reject "${test_cmd[@]}" name "$(printf '%0128d' 1)"

    for mode in a11y png; do
        "${demo[@]}" "$mode" >"$dir/before.$mode"
        "${demo[@]}" "$mode" tab click monitor set-value volume 42 increment volume tab >"$dir/after.$mode"
        "${demo[@]}" "$mode" focus volume click monitor set-value volume 50 decrement volume | cmp - "$dir/after.$mode"
        "${demo[@]}" "$mode" set-value volume 99 click reset | cmp - "$dir/before.$mode"
        "${demo[@]}" "$mode" back | cmp - <("${demo[@]}" "$mode" focus reset)
        if cmp -s "$dir/before.$mode" "$dir/after.$mode"; then exit 1; fi
        reject "${demo[@]}" "$mode" click monitor click limit
        reject "${demo[@]}" "$mode" tab focus missing
    done
    cmp "$dir/after.a11y" tests/semantics.json
    reject "${demo[@]}" a11y click
    reject "${demo[@]}" a11y set-value volume
    for bad in -1 1.5 4294967296 10000000000; do
        reject "${demo[@]}" a11y set-value volume "$bad"
    done
    # Decode the fixture independently and exercise every advertised action
    # and every unsupported role/action pair on the same consumer.
    python3 - "$dir" "${demo[@]}" <<'PY'
import json
from pathlib import Path
import subprocess
import sys
import zlib

directory = Path(sys.argv[1])
demo = sys.argv[2:]
fixture = json.loads((directory / "escaped.json").read_bytes())
assert fixture["generation"] == 10
box, tea, water, vol, mixed, resolved = fixture["children"]
assert box["role"] == "check-box" and tea["role"] == water["role"] == "list-box-option"
assert box["key"] == 'a"b\\c\t' and box["name"] == ''.join(map(chr, range(1, 32)))
assert box["states"] == ["focused", "mixed"] and "bounds" not in box
assert tea["name"] == "Café 茶 🍵" and tea["states"] == ["disabled", "selected"]
assert "actions" not in tea and water["states"] == ["unselected"]
assert vol["value"] == '40% "left"\\right\r\n' and vol["range"] == [40, 0, 100, 5]
assert mixed["value"] == "Mixed" and mixed["range"] == [None, 0, 100, 5]
assert "value" not in resolved and resolved["range"] == [25, 0, 100, 5]

tree = json.loads((directory / "before.a11y").read_bytes())
assert tree["children"][0]["name"] == 'Studio "A"\nMonitor mix'
for node in tree["children"]:
    for action in ("focus", "click", "increment", "decrement", "set-value", "unknown"):
        request = [action, node["key"]] + (["42"] if action == "set-value" else [])
        result = subprocess.run([*demo, "a11y", *request], capture_output=True)
        if action in node.get("actions", []):
            assert result.returncode == 0, request
            focused = [n["key"] for n in json.loads(result.stdout)["children"]
                       if "focused" in n.get("states", [])]
            assert focused == ([node["key"]] if action == "focus" else []), request
        else:
            assert result.returncode == 2 and not result.stdout, request

# Crude encodes one IDAT with an unfiltered RGB row after each filter byte.
png = (directory / "after.png").read_bytes()
assert png[37:41] == b"IDAT"
pixels = zlib.decompress(png[41:41 + int.from_bytes(png[33:37], "big")])
assert len(pixels) == 412 * (496 * 3 + 1)
def pixel(x, y):
    at = y * (496 * 3 + 1) + 1 + x * 3
    return tuple(pixels[at:at + 3])
assert pixel(402, 100) == (248, 244, 228)  # off
assert pixel(228, 196) == (248, 244, 228)  # volume 45
assert pixel(248, 148) == (255, 189, 76)   # focus
PY
    echo "Verified semantics on $target"
}

verify_target "$host"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    verify_target linux-arm64 "$QEMU_AARCH64"
    for file in escaped.json before.a11y after.a11y before.png after.png; do
        cmp "$d/$host/$file" "$d/linux-arm64/$file"
    done
    if [[ -n ${OIL_ARM64:-} ]]; then
        "$QEMU_AARCH64" "$OIL_ARM64" build "${unit[@]}" -o "$d/native-unit" --target linux-arm64
        "$QEMU_AARCH64" "$OIL_ARM64" build "${studio[@]}" -o "$d/native-studio" --target linux-arm64
        cmp "$d/native-unit" "$d/linux-arm64/unit"
        cmp "$d/native-studio" "$d/linux-arm64/studio"
        echo "Identical ARM64 builds from both seeds"
    fi
    echo "Identical x64 and ARM64 inspection JSON and PNGs"
fi
