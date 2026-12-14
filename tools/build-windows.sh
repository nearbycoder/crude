#!/usr/bin/env bash
# Cross-build a freestanding Windows x64 GUI from locked Oil sources.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 1 || $1 != *.exe || -e $1 || -L $1 ]]; then
    echo "Usage: tools/build-windows.sh NEW_PATH.exe" >&2
    exit 2
fi
host=$(tools/oil-host.sh)
mkdir -p "$(dirname "$1")"
work=$(mktemp -d "$(dirname "$1")/.win32.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
if [[ -z ${CRUDE_OIL_SNAPSHOT:-} ]]; then
    tools/oil-snapshot.sh "$work/oil"
    CRUDE_OIL_SNAPSHOT="$work/oil"
fi
boot="$CRUDE_OIL_SNAPSHOT/bootstrap"
seed="$boot/seeds/oil-$host"
target="$boot/targets/windows"
"$seed" build tools/windows/prepare.oil -o "$work/prepare"
for kind in pe x64; do
    "$work/prepare" "$kind" "$target/$kind.oil" "$work/$kind.oil"
done
"$seed" build "$target"/{source,expressions,statements}.oil "$work"/{pe,x64}.oil \
    tools/windows/target.oil "$target/main.oil" -o "$work/crude-win"
app=(tools/windows/api.oil src/{surface,semantics,flex}.oil examples/macos/model.oil \
    src/win32.oil examples/windows/{views,host,preferences,main}.oil)
"$work/crude-win" check --json "${app[@]}"
"$work/crude-win" build "${app[@]}" -o "$work/Cadence.exe"
ln "$work/Cadence.exe" "$1"
echo "Built $1"
