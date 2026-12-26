#!/usr/bin/env bash
# Run after tools/check.sh has built the Debug assembly and imported resources.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8 LIBGL_ALWAYS_SOFTWARE=1
engine=$(command -v godot)
test_dir=$(mktemp -d)
trap 'rm -rf -- "$test_dir"' EXIT
export XDG_DATA_HOME="$test_dir/state"
mkdir -p "$XDG_DATA_HOME"
if [[ $(uname -s) != Linux || $("$engine" --version) != 4.8.*mono* ]]; then
    echo 'Expected Linux and Godot 4.8 .NET' >&2
    exit 1
fi

mode=${1:-}
case "$mode" in
    '') runner=(xvfb-run -a -s '-screen 0 1280x1024x24' "$engine" --audio-driver Dummy --display-driver x11 --rendering-method gl_compatibility) ;;
    --layout-only) runner=("$engine" --headless) ;;
    *) echo 'Usage: bash tools/gallery.sh [--layout-only]' >&2; exit 1 ;;
esac
for size in 390x844 360x800; do
    args=()
    export GALLERY_OUTPUT="$test_dir/gallery"
    if [[ "$size" == 360x800 ]]; then
        args+=(--narrow)
        export GALLERY_OUTPUT="$GALLERY_OUTPUT/narrow"
    fi
    if [[ -n "$mode" ]]; then args+=("$mode"); fi
    mkdir -p "$GALLERY_OUTPUT"
    log="$test_dir/$size.log"
    if ! timeout 180 "${runner[@]}" --path . --resolution "$size" --fixed-fps 60 \
          --script res://tests/gallery.gd -- "${args[@]}" >"$log" 2>&1 ||
       grep -qE '(^| )ERROR:' "$log" || ! grep -Fxq "GALLERY 24 $size OK" "$log"; then
        cat "$log" >&2
        exit 1
    fi
    cat "$log"
done
if [[ -z "$mode" ]]; then
    mkdir -p build/gallery
    cp -R "$test_dir/gallery/." build/gallery/
fi
