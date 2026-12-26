#!/usr/bin/env bash
# Only main uses the release keystore. A preview always has a distinct app ID and a temporary key.
set -euo pipefail
set +x
cd "$(dirname "$0")/.."
for tool in dotnet godot apksigner aapt zipalign unzip sha256sum keytool openssl; do command -v "$tool" >/dev/null; done
[[ $(godot --version) == 4.8.*mono* ]] || { echo 'Use Godot 4.8 .NET'; exit 1; }
mkdir -p build
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
case "${1:-release}" in
    release)
        preset='Android ARM64'
        package=io.github.yumei1010.dungeon.atlas
        output=DungeonAtlas-arm64.apk
        for key in GODOT_ANDROID_KEYSTORE_RELEASE_PATH GODOT_ANDROID_KEYSTORE_RELEASE_USER GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD; do
            if [[ -z "${!key:-}" ]]; then
                echo "Missing environment variable $key" >&2
                exit 1
            fi
        done
        [[ -f "$GODOT_ANDROID_KEYSTORE_RELEASE_PATH" ]] || { echo 'Keystore missing.' >&2; exit 1; }
        ;;
    preview)
        preset='Preview ARM64'
        package=io.github.yumei1010.dungeon.atlas.previewui
        output=DungeonAtlas-Preview-arm64.apk
        # Create the temporary test key outside the checkout.
        umask 077
        export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$scratch/test.p12"
        export GODOT_ANDROID_KEYSTORE_RELEASE_USER=atlas-lab
        GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=$(openssl rand -hex 24)
        export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD
        keytool -genkeypair -keystore "$GODOT_ANDROID_KEYSTORE_RELEASE_PATH" -storetype PKCS12 \
          -alias "$GODOT_ANDROID_KEYSTORE_RELEASE_USER" -storepass:env GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD \
          -dname "CN=DungeonAtlas Lab" -keyalg RSA -keysize 3072 -validity 3650 -noprompt
        ;;
    *) echo 'Expected release or preview.' >&2; exit 1 ;;
esac
apk="$scratch/DungeonAtlas.apk"
dotnet build DungeonAtlas.csproj
godot --headless --path . --import
godot --headless --path . --export-release "$preset" "$apk" 2>&1 | tee "$scratch/export.log"
if grep -Eq '(^| )ERROR:|^SCRIPT ERROR:' "$scratch/export.log"; then
    echo 'Godot logged an export error.' >&2; exit 1
fi
apksigner verify --verbose "$apk"
zipalign -c -P 16 4 "$apk"
aapt dump badging "$apk" > "$scratch/app"
grep -F "package: name='$package'" "$scratch/app"
grep "^native-code: 'arm64-v8a'$" "$scratch/app"
aapt dump permissions "$apk" > "$scratch/perms"
if grep -q 'android.permission.INTERNET' "$scratch/perms"; then
    echo 'Unexpected Internet permission in offline app' >&2; exit 1
fi
unzip -tq "$apk"
python3 tools/check_assemblies.py "$apk"
for path in data/*.json licenses/*.txt; do
    unzip -p "$apk" "assets/$path" | cmp - "$path"
done
unzip -Z1 "$apk" > "$scratch/paths"
if grep -Eq '^assets/(tools|tests|build)/|[.](jks|keystore|p12)$' "$scratch/paths"; then
    echo 'Unexpected development or signing files' >&2; exit 1
fi
mv -f "$apk" "build/$output"
(cd build && sha256sum "$output" | tee "$output.sha256")
