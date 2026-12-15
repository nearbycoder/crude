#!/usr/bin/env bash
# Use only the sources and compiler named by the lock.
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
if [[ $# != 1 || -e $1 || -L $1 ]]; then
    echo "Usage: tools/build-workspace.sh NEW_OUTPUT[.app]" >&2
    exit 2
fi
mkdir -p "$(dirname "$1")"
work=$(mktemp -d "$(dirname "$1")/.desktop.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
tools/oil-snapshot.sh "$work/pin"
tools/rebuild-oil.sh "$work/pin" "$work/compiler"
inputs=()
while IFS= read -r path; do inputs+=("$path"); done <examples/workspace/sources.txt
"$work/compiler" build --checked "${inputs[@]}" -o "$work/RelayCore"
if [[ $1 == *.app ]]; then
    [[ $host == macos-arm64 ]] || { echo 'Build the .app on Apple silicon' >&2; exit 2; }
    bundle="$work/Relay.app"
    mkdir -p "$bundle/Contents/MacOS"
    cp tools/desktop/Info.plist "$bundle/Contents/"
    mv "$work/RelayCore" "$bundle/Contents/MacOS/"
    flags=(-fobjc-arc)
    if [[ ${CRUDE_TEST_DIR:-} ]]; then flags+=(-DCRUDE_DESKTOP_TEST); fi
    clang "${flags[@]}" -fmodules -mmacosx-version-min=13.0 -framework AppKit \
        tools/desktop/Presenter.m -o "$bundle/Contents/MacOS/Relay"
    codesign --force --sign - "$bundle/Contents/MacOS/RelayCore"
    codesign --sign - "$bundle"
    codesign --verify --strict "$bundle"
    mv "$bundle" "$1"
else
    ln "$work/RelayCore" "$1"
fi
