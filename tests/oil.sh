#!/usr/bin/env bash
# Exercise updater safeguards offline, without running either seed.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export OIL_HOME="$d/oil" LC_ALL=C
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
fixture_commit() {
    git add .
    git -c user.email=test@example.org -c user.name=Test commit -qm "$1"
}

git init -q "$OIL_HOME"
(
    cd "$OIL_HOME"
    echo original > README
    fixture_commit initial
    mkdir -p bootstrap/{seeds,lib/fixed,targets/wasm}
    echo '# Freestanding Oil 1.2.3-test' > bootstrap/README.md
    touch bootstrap/{oil.oil,lib/fixed/fixed.oil,targets/wasm/source.oil}
    echo arm64 > bootstrap/seeds/oil-linux-arm64
    echo x64 > bootstrap/seeds/oil-linux-x64
    (cd bootstrap && sha256sum seeds/* > SHA256SUMS)
    fixture_commit base
    git -c user.email=test@example.org -c user.name=Test tag -a v0.2.0 -m "Test release"
    echo doc > README
    fixture_commit docs
    echo damaged > bootstrap/seeds/oil-linux-x64
    fixture_commit broken
    echo dirty > bootstrap/oil.oil
    echo dirty > bootstrap/README.md
)
git init -q "$d/crude"
mkdir "$d/crude/tools"
cp tools/{check-oil,oil-snapshot,driver-inputs}.sh "$d/crude/tools/"
cd "$d/crude"
git -C "$OIL_HOME" rev-parse HEAD~2 > oil.lock
fixture_commit locked
tools/oil-snapshot.sh snapshot
grep -Fxq '# Freestanding Oil 1.2.3-test' snapshot/bootstrap/README.md
test ! -s snapshot/bootstrap/oil.oil
cmp snapshot/oil.lock oil.lock
tools/check-oil.sh --update refs/tags/v0.2.0 > log
grep -Fxq "Checking Oil $(<oil.lock) against $(<oil.lock)" log
grep -q 'inputs unchanged' log
tools/check-oil.sh --update HEAD~1 > log
grep -q 'inputs unchanged' log
git diff --exit-code HEAD -- oil.lock

reject_update() {
    cp oil.lock before
    if tools/check-oil.sh --update "$1" > log 2>&1; then exit 1; fi
    grep -q "$2" log || { cat log >&2; exit 1; }
    cmp before oil.lock
}
reject_update HEAD~3 'outside its history'
reject_update HEAD 'oil-linux-x64: FAILED'
# The updater must notice a driver-only change, even with identical seeds.
# The damaged seed in both revisions stops the check before execution.
(
    cd "$OIL_HOME"
    git restore bootstrap/oil.oil
    mkdir -p bootstrap/tools/odriver
    echo driver > bootstrap/tools/odriver/main.oil
    fixture_commit driver
)
git -C "$OIL_HOME" rev-parse HEAD~1 > oil.lock
fixture_commit newer
reject_update HEAD 'oil-linux-x64: FAILED'
echo edited > oil.lock
reject_update HEAD 'local changes'
echo "Verified Oil snapshot isolation, annotated release tags, unchanged inputs and rejected lock updates"
