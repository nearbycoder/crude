#!/usr/bin/env bash
# Optional source comparisons. The supplied checkout is read-only. Runtime
# builds and the ordinary gallery checks have no Rust dependency.
set -euo pipefail
ref=$(realpath "${1:?pass a Rune checkout at d14c951}")
cd "$(dirname "$0")/.."
pin=d14c95174d9eaa414724c7c3fc16035a522790fd
if [[ $(git -C "$ref" rev-parse HEAD) != "$pin" ]] || ! git -C "$ref" diff --quiet HEAD --; then
    echo "Expected unmodified Rune sources at $pin" >&2
    exit 1
fi
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac
export OIL_HOME=${OIL_HOME:-"$PWD/../oil"}
export OIL=${OIL:-"$OIL_HOME/bootstrap/seeds/oil-$host"}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for check in tests/*{reference,compare}.{py,sh}; do
    [[ -f "$check" ]] || continue
    echo "Comparing $check"
    case "$check" in
        *.sh) "$check" "$ref" ;;
        *.py) python3 "$check" "$ref" ;;
    esac
done
"$OIL" build src/{surface,text,png,ui,widgets,list,slider,springs}.oil \
    examples/springs.oil tests/springs.oil -o "$work/springs"
python3 tests/springs.py "$ref" "$work/springs"
RUNE_EASING="$ref/crates/rune-motion/src/easing.rs" python3 tests/transition.py --pointer
