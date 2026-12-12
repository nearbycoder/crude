#!/usr/bin/env bash
# Rebuild from a known Wasm compiler without changing the sibling checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
if (( $# > 1 )) || [[ -n ${1:-} && $1 != --publish ]]; then
    echo "Usage: tools/pages.sh [--publish]" >&2
    exit 1
fi
mkdir -p out
work=$(mktemp -d "$PWD/out/pages.XXXXXXXX")
pin=0172b6bc6dbe07f25565f24ae96548b3654ba7c7
git -C "${OIL_HOME:-../oil}" archive "$pin" bootstrap/seeds bootstrap/lib/fixed bootstrap/targets/wasm |
    tar -xf - -C "$work"
unset OIL
OIL_HOME=$work python3 tools/pages.py "$work/public"
echo "Built $work/public"
if [[ ${1:-} == --publish ]]; then
    # Publish only the generated files. Use an independent index and keep
    # the history of the previous site. Concurrent updates fail normally.
    commit=$(git rev-parse HEAD)
    git diff --quiet HEAD --
    parents=()
    if git ls-remote --exit-code origin refs/heads/gh-pages >/dev/null; then
        git fetch origin refs/heads/gh-pages
        parents=(-p "$(git rev-parse FETCH_HEAD)")
    fi
    git_dir=$(git rev-parse --absolute-git-dir)
    export GIT_DIR=$git_dir GIT_INDEX_FILE="$work/pages.index" GIT_WORK_TREE="$work/public"
    cd "$work/public"
    git add -Af .
    tree=$(git write-tree)
    git ls-tree --name-only "$tree" | grep -qx index.html
    site=$(git commit-tree "$tree" "${parents[@]}" -m "Publish Crude demos from $commit")
    git push origin "$site:refs/heads/gh-pages"
fi
