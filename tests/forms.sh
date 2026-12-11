#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -m)" in
    x86_64) host=linux-x64 ;;
    aarch64) host=linux-arm64 ;;
    *) exit 1 ;;
esac

oil=${OIL:-../oil/bootstrap/seeds/oil-$host}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
lib=(src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil src/list.oil src/slider.oil)
unit=("${lib[@]}" src/forms.oil examples/forms.oil tests/forms.oil)

# Run the stock gallery when registered. On the independent forms branch
# generate just the two hooks needed by the host (bitmap handles --image).
if ! grep -qx forms examples/scenes.txt; then
    "$oil" build tools/registry.oil -o "$d/forms_registry" --target "$host"
    "$d/forms_registry" bitmap forms >"$d/forms_dispatch.oil"
    gallery=("${lib[@]}" src/script.oil src/x11.oil src/inflate.oil src/image.oil
             src/bitmap.oil examples/bitmap.oil src/forms.oil examples/forms.oil
             "$d/forms_dispatch.oil" examples/gallery.oil examples/gallery_input.oil
             examples/gallery_window.oil examples/gallery_main.oil)
fi

verify_forms() {
    local target=$1 dir="$d/$1"
    shift
    mkdir "$dir"
    "$oil" build "${unit[@]}" -o "$dir/forms_test" --target "$target"
    if [[ -e $d/forms_dispatch.oil ]]; then
        "$oil" build "${gallery[@]}" -o "$dir/forms_gallery" --target "$target"
    else
        OIL="$oil" tools/build-gallery.sh "$dir/forms_gallery" "$target"
    fi
    "$@" "$dir/forms_test"
    local bad status
    for bad in capacity overflow outside epoch big-epoch duplicate empty key index long default length range maximum unknown kind full late late-async; do
        status=0
        "$@" "$dir/forms_test" "$bad" >"$d/out" 2>"$d/error" || status=$?
        if [[ $status != 2 || -s $d/out ]]; then
            echo "Expected form construction failure for $bad" >&2
            exit 1
        fi
    done
    python3 tests/forms.py "$dir" "$@" "$dir/forms_gallery"
    echo "Verified form state, controls, field errors and timed submissions on $target"
}

verify_forms "$host"
if [[ $host == linux-x64 && -n ${QEMU_AARCH64:-} ]]; then
    verify_forms linux-arm64 "$QEMU_AARCH64"
    for file in "$d/$host/"forms_*.{json,png,rgb}; do
        cmp "$file" "$d/linux-arm64/${file##*/}"
    done
    echo "Identical x64 and ARM64 JSON, RGB and PNG output"
    if [[ -n ${OIL_ARM64:-} ]]; then
        "$QEMU_AARCH64" "$OIL_ARM64" build "${unit[@]}" -o "$d/forms_native" --target linux-arm64
        cmp "$d/forms_native" "$d/linux-arm64/forms_test"
        echo "Identical ARM64 form test executables from both seeds"
    fi
fi
