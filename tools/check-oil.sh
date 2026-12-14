#!/usr/bin/env bash
# Compare the same Crude sources under the locked and candidate compilers.
set -euo pipefail
cd "$(dirname "$0")/.."
update=false
if [[ ${1:-} == --update ]]; then update=true; shift; fi
if (( $# > 1 )) || [[ ${1:-} == -* ]]; then
    echo "Usage: tools/check-oil.sh [--update] [OIL_REVISION]" >&2
    exit 1
fi
host=$(tools/oil-host.sh)
if [[ $host == macos-arm64 ]]; then
    echo "The full Oil comparison runs on Linux. On macOS use tools/rebuild-oil.sh to verify the locked compiler." >&2
    exit 1
fi
repo=${OIL_HOME:-../oil}
pin=$(<oil.lock)
candidate=$(git -C "$repo" rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
echo "Checking Oil $candidate against $pin"
if $update; then
    git diff --quiet HEAD -- oil.lock || { echo "oil.lock has local changes" >&2; exit 1; }
    git -C "$repo" merge-base --is-ancestor "$pin" "$candidate" ||
        { echo "Refusing to move oil.lock outside its history" >&2; exit 1; }
    app=bootstrap/tools/omac/mac-app/App.pack
    if git -C "$repo" cat-file -e "$pin:$app" 2>/dev/null &&
       ! git -C "$repo" cat-file -e "$candidate:$app" 2>/dev/null; then
        echo "Candidate removed the locked Mac app starter" >&2
        exit 1
    fi
    source tools/driver-inputs.sh
    if git -C "$repo" diff --quiet "$pin" "$candidate" -- \
        "${driver_inputs[@]}" bootstrap/{lib/fixed,targets/wasm,targets/macos,targets/windows,tools/omac}; then
        echo "Oil inputs unchanged. Keeping $pin"
        exit 0
    fi
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# Do not mix a local compiler override with libraries from the snapshots.
unset OIL OIL_ARM64
tools/oil-snapshot.sh "$work/candidate" "$candidate"
seed="$work/candidate/bootstrap/seeds"
for target in linux-x64 linux-arm64; do
    "$seed/oil-$host" build "$work/candidate/bootstrap/oil.oil" -o "$work/$target" --target "$target"
    cmp "$seed/oil-$target" "$work/$target"
done
echo "Reproduced both Linux seeds"
if [[ -f $seed/oil-macos-arm64 ]]; then
    OIL_HOME="$work/candidate" OIL="$seed/oil-$host" tools/build-hd.sh console "$work/console-mac" macos-arm64
    echo "Reproduced the Apple silicon seed and cross-built the console"
    CRUDE_OIL_SNAPSHOT="$work/candidate" tests/macos.sh
elif $update && git -C "$repo" cat-file -e "$pin:bootstrap/seeds/oil-macos-arm64" 2>/dev/null; then
    echo "Candidate removed the Apple silicon compiler" >&2
    exit 1
fi
if [[ -f $work/candidate/bootstrap/targets/windows/pe.oil ]]; then
    CRUDE_OIL_SNAPSHOT="$work/candidate" tests/windows.sh
elif $update && git -C "$repo" cat-file -e "$pin:bootstrap/targets/windows/pe.oil" 2>/dev/null; then
    echo "Candidate removed the Windows compiler" >&2
    exit 1
fi
starter=bootstrap/tools/odriver/templates/desktop.oil
if git -C "$repo" cat-file -e "$candidate:$starter" 2>/dev/null; then
    tests/driver.sh "$candidate"
elif $update && git -C "$repo" cat-file -e "$pin:$starter" 2>/dev/null; then
    echo "Candidate removed the locked desktop starter" >&2
    exit 1
else
    echo "Desktop starter skipped for an older Oil revision"
fi
if [[ $candidate != "$pin" ]]; then
    tools/oil-snapshot.sh "$work/baseline" "$pin"
    OIL_HOME="$work/baseline" python3 tools/pages.py "$work/previous" --reference-out "$work/reference.json"
fi
export OIL_HOME="$work/candidate" OIL="$seed/oil-$host" OIL_ARM64="$seed/oil-linux-arm64"
python3 tools/pages.py "$work/current"
if [[ $candidate != "$pin" ]]; then
    echo "Comparing candidate Wasm with the locked native pixels and trees"
    node tests/pages.mjs "$work/current" "$work/reference.json"
fi
if [[ -n ${PLAYWRIGHT_MODULE:-} || -n ${CHROMIUM:-} ]]; then
    node tests/pages-browser.mjs "$work/current"
else
    echo "Browser checks skipped. Set PLAYWRIGHT_MODULE or CHROMIUM to enable them."
fi
if [[ $host == linux-x64 && -z ${QEMU_AARCH64:-} ]]; then
    echo "ARM64 execution skipped. Set QEMU_AARCH64 to enable it."
fi
if [[ -z ${XVFB:-} ]]; then echo "Window tests skipped. Set XVFB to enable them."; fi
tests/verify.sh
tests/dom.sh
tools/reload/verify.sh
if [[ -n ${RUNE:-} ]]; then
    tests/rune.sh "$RUNE"
else
    echo "Rune comparisons skipped. Set RUNE to the pinned reference checkout to enable them."
fi
if $update; then
    if [[ $(<oil.lock) != "$pin" ]]; then
        echo "oil.lock changed during verification" >&2
        exit 1
    fi
    printf '%s\n' "$candidate" > oil.lock
    echo "Updated oil.lock to $candidate"
fi
