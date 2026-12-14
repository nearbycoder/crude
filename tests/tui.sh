#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
host=$(tools/oil-host.sh)
if [[ -z ${OIL:-} ]]; then
    tools/oil-snapshot.sh "$work/oil"
    export OIL_HOME="$work/oil"
fi
source tools/oil-env.sh "$work" "$host"
sources=(src/{surface,utf8,tui,tui_input,tui_widgets,tui_markdown,tui_motion}.oil tests/tui.oil)
"$OIL" build --checked "${sources[@]}" -o "$work/unit"
"$work/unit"
tools/build-tui.sh --portable "$work/studio"
for target in linux-x64 linux-arm64 macos-arm64; do test -x "$work/studio/app-$target"; done
tools/build-tui.sh "$work/counter" examples/terminal/counter.oil
if [[ $host == macos-arm64 ]]; then
    python3 tests/tui.py "$work/studio/run" "$work/counter/run"
else
    tools/build-gallery.sh "$work/gallery"
    python3 tests/tui.py "$work/studio/run" "$work/counter/run" "$work/gallery"
fi
if [[ ${TUI_SSH:-0} == 1 ]]; then
    python3 -B tests/tui_ssh.py "$work/studio/run"
fi
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    "$OIL" build --checked "${sources[@]}" -o "$work/unit-arm64" --target linux-arm64
    "$QEMU_AARCH64" "$work/unit-arm64"
    mkdir "$work/arm-studio"
    cp "$work/studio/run" "$work/arm-studio/"
    cp "$work/studio/app-linux-arm64" "$work/arm-studio/app"
    TUI_TARGET=linux-arm64 tools/build-tui.sh "$work/arm-counter" examples/terminal/counter.oil
    for bundle in "$work/arm-studio" "$work/arm-counter"; do
        mv "$bundle/app" "$bundle/app.arm64"
        cat > "$bundle/app" <<'SH'
#!/usr/bin/env bash
exec "$QEMU_AARCH64" "$(dirname "$0")/app.arm64" "$@"
SH
        chmod +x "$bundle/app"
    done
    python3 tests/tui.py "$work/arm-studio/run" "$work/arm-counter/run" "$work/gallery"
    for mode in --ansi --text --tree; do
        printf '/vol\r63\r' | "$work/studio/run" "$mode" > "$work/expected"
        printf '/vol\r63\r' | "$work/arm-studio/run" "$mode" | cmp - "$work/expected"
    done
    echo "Identical Linux x64 and ARM64 terminal replays"
fi
