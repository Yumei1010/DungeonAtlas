#!/usr/bin/env bash
# Run after tools/check.sh. Signing material stays outside the repository.
set -euo pipefail
cd "$(dirname "$0")/.."
for key in GODOT_ANDROID_KEYSTORE_RELEASE_PATH GODOT_ANDROID_KEYSTORE_RELEASE_USER GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD; do
    if [[ -z "${!key:-}" ]]; then
        echo "Missing environment variable $key" >&2
        exit 1
    fi
done
[[ -f "$GODOT_ANDROID_KEYSTORE_RELEASE_PATH" ]] || { echo 'Keystore missing.' >&2; exit 1; }
for tool in godot apksigner aapt zipalign unzip sha256sum; do command -v "$tool" >/dev/null; done
mkdir -p build
scratch=$(mktemp -d "$PWD/build/.export.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
apk="$scratch/DungeonAtlas.apk"
godot --headless --path . --import
godot --headless --path . --export-release 'Android ARM64' "$apk"
apksigner verify --verbose "$apk"
zipalign -c -P 16 4 "$apk"
aapt dump badging "$apk" > "$scratch/app"
grep "^package: name='io.github.yumei1010.dungeon.atlas'" "$scratch/app"
grep "^native-code: 'arm64-v8a'$" "$scratch/app"
aapt dump permissions "$apk" > "$scratch/perms"
if grep -q 'android.permission.INTERNET' "$scratch/perms"; then
    echo 'Unexpected Internet permission in offline app' >&2; exit 1
fi
unzip -tq "$apk"
for path in data/*.json licenses/*.txt; do
    unzip -p "$apk" "assets/$path" | cmp - "$path"
done
unzip -Z1 "$apk" > "$scratch/paths"
if grep -Eq '^assets/(tools|tests|build)/|[.](jks|keystore|p12)$' "$scratch/paths"; then
    echo 'Unexpected development or signing files' >&2; exit 1
fi
mv -f "$apk" build/DungeonAtlas-arm64.apk
(cd build && sha256sum DungeonAtlas-arm64.apk | tee DungeonAtlas-arm64.apk.sha256)
