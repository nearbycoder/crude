#!/usr/bin/env bash
# Exercise updater safeguards offline, without running either seed.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export OIL_HOME="$d/oil" LC_ALL=C
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1

# The CPU alone cannot distinguish translated Mac shells from Linux x64.
mkdir "$d/bin"
cat > "$d/bin/uname" <<'EOF'
#!/usr/bin/env bash
case $1 in
    -s) echo "$TEST_OS" ;;
    -m) echo "$TEST_MACHINE" ;;
    *) exit 1 ;;
esac
EOF
chmod +x "$d/bin/uname"
probe_host() {
    TEST_OS="$1" TEST_MACHINE="$2" PATH="$d/bin:$PATH" tools/oil-host.sh
}
test "$(probe_host Linux x86_64)" = linux-x64
test "$(probe_host Linux aarch64)" = linux-arm64
test "$(probe_host Darwin arm64)" = macos-arm64
if probe_host Darwin x86_64 2>"$d/error"; then exit 1; fi
grep -q 'Apple silicon' "$d/error"
if probe_host Windows x86_64 2>"$d/error"; then exit 1; fi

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
cp tools/{check-oil,oil-host,oil-snapshot,driver-inputs}.sh "$d/crude/tools/"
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
# A change confined to the Mac compiler must trigger verification as well.
(
    cd "$OIL_HOME"
    mkdir -p bootstrap/targets/macos
    echo mac > bootstrap/targets/macos/rebuild.sh
    fixture_commit mac
)
git -C "$OIL_HOME" rev-parse HEAD~1 > oil.lock
fixture_commit mac-base
reject_update HEAD 'oil-linux-x64: FAILED'
# Include a change limited to the PE backend in the upgrade decision.
(
    cd "$OIL_HOME"
    mkdir -p bootstrap/targets/windows
    echo win > bootstrap/targets/windows/pe.oil
    fixture_commit win
)
git -C "$OIL_HOME" rev-parse HEAD~1 > oil.lock
fixture_commit win-base
reject_update HEAD 'oil-linux-x64: FAILED'
# A driver-only patch keeps the compiler seed byte identical.
(
    cd "$OIL_HOME"
    mkdir -p bootstrap/tools/omac
    echo driver > bootstrap/tools/omac/main.oil
    fixture_commit omac
)
git -C "$OIL_HOME" rev-parse HEAD~1 > oil.lock
fixture_commit omac-base
reject_update HEAD 'oil-linux-x64: FAILED'
(
    cd "$OIL_HOME"
    mkdir -p bootstrap/tools/omac/mac-app
    echo starter > bootstrap/tools/omac/mac-app/App.pack
    fixture_commit starter
    rm bootstrap/tools/omac/mac-app/App.pack
    fixture_commit removed
)
git -C "$OIL_HOME" rev-parse HEAD~1 > oil.lock
fixture_commit omac-starter
reject_update HEAD 'removed the locked Mac app starter'
echo edited > oil.lock
reject_update HEAD 'local changes'
echo "Verified Oil snapshot isolation, annotated release tags, unchanged inputs and rejected lock updates"
