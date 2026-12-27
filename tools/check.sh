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
if [[ $("$engine" --version) != 4.8.*mono* ]]; then
    echo 'Expected Godot 4.8 .NET' >&2
    exit 1
fi
python3 tools/check_data.py
python3 tools/check_field.py
python3 tools/check_battle.py
dotnet build DungeonAtlas.csproj
export XDG_DATA_HOME="$test_dir/state"
mkdir -p "$XDG_DATA_HOME"
# Each badge run reopens the app. Repeat in fresh processes and isolated
# directories to catch intermittent renderer teardown failures.
for run in import transfer_data battle_actions boss_actions guide_actions badge_actions-{1..3} badge_steps badge_save search catalog combat ui check actions ui_actions field_actions lifecycle seed upgrade verify recovery; do
    task=${run%-*}
    case "$task" in
        import) args=(--import) ;;
        ui_actions|field_actions|badge_actions|badge_steps|badge_save|guide_actions|transfer_data|battle_actions|boss_actions|lifecycle)
            export XDG_DATA_HOME="$test_dir/$run/ui-$task"
            mkdir -p "$XDG_DATA_HOME"
            case "$task" in
                ui_actions|field_actions|badge_actions|badge_steps|badge_save|guide_actions|transfer_data|battle_actions|boss_actions) script="$task" ;;
                lifecycle) script=ui_lifecycle ;;
            esac
            args=(--fixed-fps 60 --script "res://tests/$script.gd")
            if [[ $task == badge_actions ]]; then args=(--verbose "${args[@]}"); fi ;;
        combat|catalog|ui) args=(--fixed-fps 60 --script "res://tests/${task}_parity.gd") ;;
        recovery)
            export XDG_DATA_HOME="$test_dir/reader-recovery"
            mkdir -p "$XDG_DATA_HOME"
            args=(--fixed-fps 60 --script res://tests/reader_recovery.gd) ;;
        search) export XDG_DATA_HOME="$test_dir/state"; args=(--script res://tests/search_parity.gd) ;;
        seed|upgrade|verify)
            export XDG_DATA_HOME="$test_dir/reader-compat"
            mkdir -p "$XDG_DATA_HOME"
            args=(--fixed-fps 60 --script res://tests/reader_compat.gd -- "$task") ;;
        check) args=(--fixed-fps 60 --script res://tests/check.gd) ;;
        actions) args=(--script res://tests/actions.gd) ;;
    esac
    log="$test_dir/$run.log"
    if ! timeout 240 "$engine" --headless --path . "${args[@]}" >"$log" 2>&1 || grep -qE '(^| )(SCRIPT )?ERROR:' "$log"; then
        cat "$log" >&2
        exit 1
    fi
    case "$task" in
        import) echo "Godot import OK" ;;
        ui) grep -E '^UI_PARITY [0-9]+ scenes OK$' "$log" ;;
        badge_actions|badge_steps|badge_save|guide_actions|transfer_data|battle_actions|boss_actions) grep -E "^${task^^} [0-9]+ OK$" "$log" ;;
        field_actions) grep -E '^FIELD_ACTIONS [0-9]+ OK$' "$log" ;;
        ui_actions) grep -E '^UI_ACTIONS [0-9]+ OK$' "$log" ;;
        lifecycle) grep -E '^UI_LIFECYCLE [0-9]+ OK$' "$log" ;;
        combat) grep -E '^COMBAT_PARITY .* OK$' "$log" ;;
        catalog) grep -E '^CATALOG_PARITY [0-9]+ OK$' "$log" ;;
        recovery) grep -E '^READER_RECOVERY [0-9]+ OK$' "$log" ;;
        search) grep -E '^SEARCH_PARITY [0-9]+ ordered queries OK$' "$log" ;;
        seed|upgrade|verify) grep -F "READER_COMPAT $task OK" "$log" ;;
        check) grep -E '^RESULT [1-9][0-9]* checks, 0 issues$' "$log" ;;
        actions) grep -F 'ACTIONS complete, problems 0' "$log" ;;
    esac
done
