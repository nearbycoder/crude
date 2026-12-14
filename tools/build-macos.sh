#!/usr/bin/env bash
# Build a local, ad-hoc signed Apple silicon app. Linux can check codegen
# and emit an arm64 Mach-O object, but has no Apple SDK or AppKit.
set -euo pipefail
cd "$(dirname "$0")/.."
host=$(tools/oil-host.sh)
mode=app
if [[ ${1:-} == --object ]]; then mode=object; shift; fi
if [[ $# != 1 || -e $1 || -L $1 || ( $mode == app && $1 != *.app ) ]]; then
    echo 'Usage: tools/build-macos.sh NEW_PATH.app  or  tools/build-macos.sh --object NEW_PATH.o' >&2
    exit 2
fi
if [[ $mode == app && $host != macos-arm64 ]]; then
    echo "Run on Apple silicon with Xcode Command Line Tools. On Linux use --object with clang." >&2
    exit 1
fi
output=$1
mkdir -p "$(dirname "$output")"
work=$(mktemp -d "$(dirname "$output")/.appkit.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
if [[ -n ${CRUDE_OIL_SNAPSHOT:-} ]]; then
    bootstrap=$CRUDE_OIL_SNAPSHOT/bootstrap
else
    tools/oil-snapshot.sh "$work/oil"
    bootstrap=$work/oil/bootstrap
fi
seed="$bootstrap/seeds/oil-$host"
OIL_SEED="$seed" "$bootstrap/targets/macos/rebuild.sh" "$work/darwin"
cmp "$work/darwin/oil-macos" "$bootstrap/seeds/oil-macos-arm64"
"$seed" build "$work/darwin/src"/{before,literals,after,sha256,image,stat,redirect,runtime}.oil \
    tools/appkit/target.oil -o "$work/appkit"
"$work/appkit" --checked src/{surface,semantics,flex,appkit,appkit_digits}.oil \
    examples/macos/{model,views,host,checks,main}.oil >"$work/app.s"
cat tools/appkit/abi.s >>"$work/app.s"
clang -target arm64-apple-macos13 -c "$work/app.s" -o "$work/app.o"
if [[ $mode == object ]]; then
    ln "$work/app.o" "$output"
else
    bundle="$work/Cadence.app"
    mkdir -p "$bundle/Contents/MacOS"
    cp examples/macos/Info.plist "$bundle/Contents/"
    xcrun ld -arch arm64 -platform_version macos 13.0 "$(xcrun --sdk macosx --show-sdk-version)" \
        -syslibroot "$(xcrun --sdk macosx --show-sdk-path)" -needed_framework AppKit -lobjc -lSystem \
        "$work/app.o" -o "$bundle/Contents/MacOS/Cadence"
    codesign --sign - "$bundle"
    codesign --verify --strict "$bundle"
    mv "$bundle" "$output"
fi
echo "Built $output"
