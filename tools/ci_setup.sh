#!/usr/bin/env bash
# Isolated GitHub Actions runner setup. Expects the Android SDK and Java 17.
set -euo pipefail
: "$RUNNER_TEMP" "$GITHUB_PATH" "$GITHUB_ENV" "$ANDROID_HOME" "$JAVA_HOME_17_X64"
export JAVA_HOME="$JAVA_HOME_17_X64"
export PATH="$JAVA_HOME/bin:$PATH"
sdk_manager="$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager"
bt="$ANDROID_HOME/build-tools/36.1.0"
if [[ ! -x "$bt/apksigner" || ! -f "$ANDROID_HOME/platforms/android-36/android.jar" || ! -x "$ANDROID_HOME/platform-tools/adb" ]]; then
  "$sdk_manager" --install 'platforms;android-36' 'build-tools;36.1.0' platform-tools
fi
test -x "$sdk_manager" && test -x "$bt/zipalign"
dir="$RUNNER_TEMP/atlas-engine"
data="$dir/data"
conf="$dir/config"
templates="$data/godot/export_templates/4.8.stable"
mkdir -p "$dir/bin" "$templates" "$conf/godot"
cd "$dir"
base=https://github.com/godotengine/godot-builds/releases/download/4.8-stable
editor=Godot_v4.8-stable_linux.x86_64.zip
bundle=Godot_v4.8-stable_export_templates.tpz
download() {
    if [[ ! -e $1 ]]; then
        curl -fLsS --retry 3 --retry-all-errors --max-time 480 "$base/$1" -o "$1.part"
        mv "$1.part" "$1"
    fi
    printf '%s  %s\n' "$2" "$1" | sha512sum --check -
}
download "$editor" 3b56f9fe8f0ea24c9af9ed820d6f7897664aef4aa0fba5fa8cfc2ed6022782bba1a7a1ca69b940e680b0e942b3e154c651db1609c9eb9c96f31f2fad8352193b
download "$bundle" 1a9f118018565249d83751c9278940b08c1c00bf5c02951a55741a122cefed497fe7178832ec3818b3887f7adab03b0e4f07b0526080325292d2a08679f7e307
unzip -p "$editor" Godot_v4.8-stable_linux.x86_64 >bin/godot
chmod +x bin/godot
unzip -joq "$bundle" templates/android_release.apk templates/android_debug.apk templates/version.txt -d "$templates"
cat > "$conf/godot/editor_settings-4.8.tres" <<CONFIG
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/android_sdk_path = "$ANDROID_HOME"
export/android/java_sdk_path = "$JAVA_HOME"
CONFIG
printf '%s\n' "$dir/bin" "$bt" "$JAVA_HOME/bin" >> "$GITHUB_PATH"
printf 'XDG_DATA_HOME=%s\nXDG_CONFIG_HOME=%s\nJAVA_HOME=%s\n' "$data" "$conf" "$JAVA_HOME" >> "$GITHUB_ENV"
bin/godot --version
