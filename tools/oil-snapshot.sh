#!/usr/bin/env bash
# Extract one complete Crude toolchain without touching the Oil checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
dest=${1:?Usage: tools/oil-snapshot.sh NEW_DIRECTORY [COMMIT]}
pin=${2:-$(<oil.lock)}
if [[ ! $pin =~ ^[0-9a-f]{40}$ ]]; then
    echo "Expected a full Oil commit ID" >&2
    exit 1
fi
repo=${OIL_HOME:-../oil}
git -C "$repo" cat-file -e "$pin^{commit}" || {
    echo "Oil commit $pin missing from $repo. Fetch Oil or set OIL_HOME." >&2
    exit 1
}
mkdir "$dest"
git -C "$repo" archive "$pin" bootstrap/{README.md,SHA256SUMS,oil.oil,seeds,lib/fixed,targets/wasm} |
    tar -xf - -C "$dest"
(cd "$dest/bootstrap" && sha256sum --check --quiet SHA256SUMS)
printf '%s\n' "$pin" > "$dest/oil.lock"
