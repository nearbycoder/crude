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
inputs=(bootstrap/{README.md,SHA256SUMS,oil.oil,seeds,lib/fixed,targets/wasm})
# Older revisions used for comparisons predate the Apple silicon compiler.
if git -C "$repo" cat-file -e "$pin:bootstrap/targets/macos/rebuild.sh" 2>/dev/null; then
    inputs+=(bootstrap/targets/macos)
fi
if git -C "$repo" cat-file -e "$pin:bootstrap/targets/windows/pe.oil" 2>/dev/null; then
    inputs+=(bootstrap/targets/windows)
fi
# mac-app is available from Oil 0.4.2. Extract its locked builder dependencies
# from the same commit, including when OIL_HOME is a bare Git repository.
if git -C "$repo" cat-file -e "$pin:bootstrap/tools/omac/mac-app/App.pack" 2>/dev/null; then
    inputs+=(bootstrap/lib/ascii.oil bootstrap/tools/{odriver,omac,opack})
fi
mkdir "$dest"
git -C "$repo" archive "$pin" "${inputs[@]}" |
    tar -xf - -C "$dest"
(
    cd "$dest/bootstrap"
    if command -v sha256sum >/dev/null; then
        sha256sum --check --quiet SHA256SUMS
    else
        shasum -a 256 -c SHA256SUMS
    fi
)
printf '%s\n' "$pin" > "$dest/oil.lock"
