#!/usr/bin/env bash
# Rebuild the compiler for the running OS from an oil-snapshot.sh directory.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 2 || -z $2 || -e $2 || -L $2 ]]; then
    echo "Usage: tools/rebuild-oil.sh SNAPSHOT NEW_OUTPUT" >&2
    exit 2
fi
host=$(tools/oil-host.sh)
bootstrap=$1/bootstrap
seed="$bootstrap/seeds/oil-$host"
work=$(mktemp -d "$(dirname "$2")/.oil.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
if [[ $host == macos-arm64 ]]; then
    OIL_SEED="$seed" "$bootstrap/targets/macos/rebuild.sh" "$work/mac"
    compiler="$work/mac/oil-macos"
else
    compiler="$work/oil"
    "$seed" build "$bootstrap/oil.oil" -o "$compiler"
fi
cmp "$seed" "$compiler"
ln "$compiler" "$2"
echo "Verified oil-$host and installed $2"
