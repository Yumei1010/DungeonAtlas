#!/usr/bin/env bash
# Only the test processes use the temporary data directory.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8
engine=$(command -v godot)
test_dir=$(mktemp -d)
trap 'rm -rf -- "$test_dir"' EXIT
if [[ $(uname -s) != Linux ]]; then
    echo 'This test runner expects Linux for XDG data isolation.' >&2
    exit 1
fi
if [[ -e "$(dirname "$engine")/_sc_" || -e "$(dirname "$engine")/._sc_" ]]; then
    echo 'Please use a non-portable Godot binary for isolated tests.' >&2
    exit 1
fi
if [[ $("$engine" --version) != 4.8.* ]]; then
    echo 'Expected Godot 4.8.x' >&2
    exit 1
fi
python3 tools/check_data.py
export XDG_DATA_HOME="$test_dir/state"
mkdir -p "$XDG_DATA_HOME"
for task in import check actions; do
    case "$task" in
        import) args=(--import) ;;
        check) args=(--fixed-fps 60 --script res://tests/check.gd) ;;
        actions) args=(--script res://tests/actions.gd) ;;
    esac
    log="$test_dir/$task.log"
    if ! timeout 240 "$engine" --headless --path . "${args[@]}" >"$log" 2>&1 || grep -qE '(^| )ERROR:' "$log"; then
        cat "$log" >&2
        exit 1
    fi
    case "$task" in
        import) echo "Godot import OK" ;;
        check) grep -E '^RESULT [1-9][0-9]* checks, 0 issues$' "$log" ;;
        actions) grep -F 'ACTIONS complete, problems 0' "$log" ;;
    esac
done
