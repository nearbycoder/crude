#!/usr/bin/env bash
# Build a terminal bundle. Supply your Oil callbacks after the destination,
# or omit them to use the same Studio model as the gallery.
set -euo pipefail
cd "$(dirname "$0")/.."
portable=false
if [[ ${1:-} == --portable ]]; then portable=true; shift; fi
out=${1:?Usage: tools/build-tui.sh [--portable] NEW_DIRECTORY [APP.oil ...]}
shift
host=$(tools/oil-host.sh)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
source tools/oil-env.sh "$work" "$host"
app=("$@")
if (( $# == 0 )); then
    app=(src/{text,png,ui,widgets,slider,semantics}.oil examples/semantics.oil examples/terminal/studio.oil)
fi
sources=(src/{surface,utf8,tui,tui_input,tui_widgets,tui_markdown,tui_motion}.oil "${app[@]}" src/tui_host.oil)
# Add only a tty readiness wait and (on Darwin) the missing clock calls.
# Build private drivers in scratch. The pinned sources and seeds stay intact.
linux="$work/terminal-linux"
mac="$work/terminal-mac"
build_terminal() {
    local target=$1 file=$2
    case $target in
        linux-x64|linux-arm64)
            if [[ ! -x $linux ]]; then
                sed 's/^    runtime();$/    runtime(); terminal_bindings();/' \
                    "$OIL_HOME/bootstrap/oil.oil" > "$work/driver.oil"
                "$OIL" build "$work/driver.oil" tools/terminal/linux.oil -o "$linux"
                "$linux" check --json --all --checked "${sources[@]}" tools/terminal/linux_clock.oil
            fi
            "$linux" build --checked "${sources[@]}" tools/terminal/linux_clock.oil -o "$file" --target "$target" ;;
        macos-arm64)
            OIL_SEED="$OIL" "$OIL_HOME/bootstrap/targets/macos/rebuild.sh" "$work/darwin"
            cmp "$OIL_HOME/bootstrap/seeds/oil-macos-arm64" "$work/darwin/oil-macos"
            sed 's/^    darwin_runtime();$/    darwin_runtime(); terminal_bindings();/' \
                "$work/darwin/src/macho.oil" > "$work/macho.oil"
            "$OIL" build "$work/darwin/src"/{before,literals,after,sha256,image,stat,redirect,runtime}.oil \
                "$work/macho.oil" tools/terminal/darwin.oil -o "$mac"
            "$mac" check --json --all --checked "${sources[@]}" tools/terminal/darwin_clock.oil
            "$mac" build --checked "${sources[@]}" tools/terminal/darwin_clock.oil -o "$file" ;;
        *) echo "Expected linux-x64, linux-arm64 or macos-arm64" >&2; exit 1 ;;
    esac
}
mkdir "$work/bundle"
cp examples/terminal/run "$work/bundle/run"
if $portable; then
    cp tools/oil-host.sh "$work/bundle/host"
    for target in linux-x64 linux-arm64 macos-arm64; do
        build_terminal "$target" "$work/bundle/app-$target"
    done
else
    build_terminal "${TUI_TARGET:-$host}" "$work/bundle/app"
fi
mkdir -p -- "$(dirname "$out")"
mkdir -- "$out"
cp "$work/bundle/"* "$out/"
echo "Run $out/run"
