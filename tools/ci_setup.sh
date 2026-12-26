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
templates="$data/godot/export_templates/4.8.stable.mono"
mkdir -p "$dir/bin" "$templates" "$conf/godot"
cd "$dir"
base=https://github.com/godotengine/godot-builds/releases/download/4.8-stable
editor=Godot_v4.8-stable_mono_linux_x86_64.zip
bundle=Godot_v4.8-stable_mono_export_templates.tpz
download() {
    if [[ ! -e $1 ]]; then
        local url="$base/$1"
        if [[ $# -eq 3 ]]; then url=$3; fi
        curl -fLsS --retry 3 --retry-all-errors --max-time 480 "$url" -o "$1.part"
        mv "$1.part" "$1"
    fi
    printf '%s  %s\n' "$2" "$1" | sha512sum --check -
}
sdk=dotnet-sdk-10.0.100-linux-x64.tar.gz
download "$sdk" f78dbac30c9af2230d67ff5c224de3a5dbf63f8a78d1c206594dedb80e6909d2cc8a9d865d5105c72c2fd2aa266fc0c6c77dedac60408cbccf272b116bd11b07 "https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.100/$sdk"
download "$editor" 1f1c74707951bb597000bdeaabf5b2ce3df30db558abb5c6a8acd626893bd2cce17b53bca544e1f5ef7431e24670195220e77c236cf4c6eb84e07b0dd337ca6c
download "$bundle" 50110c0834c8a5bd183aba85842d6836798084f22f25874d8289f2a4605e2192b732aba35d9298deb46314765f36f8461526fa655f0660fc58495535b130992c
export DOTNET_ROOT="$dir/dotnet"
mkdir -p "$DOTNET_ROOT"
tar xzf "$sdk" -C "$DOTNET_ROOT"
export PATH="$DOTNET_ROOT:$PATH"
unzip -qo "$editor"
ln -sfn "$dir/Godot_v4.8-stable_mono_linux_x86_64/Godot_v4.8-stable_mono_linux.x86_64" bin/godot
chmod +x bin/godot
unzip -joq "$bundle" templates/android_release.apk templates/android_debug.apk templates/version.txt -d "$templates"
cat > "$conf/godot/editor_settings-4.8.tres" <<CONFIG
[gd_resource type="EditorSettings" format=3]

[resource]
export/android/android_sdk_path = "$ANDROID_HOME"
export/android/java_sdk_path = "$JAVA_HOME"
CONFIG
printf '%s\n' "$dir/bin" "$bt" "$JAVA_HOME/bin" "$DOTNET_ROOT" >> "$GITHUB_PATH"
printf 'XDG_DATA_HOME=%s\nXDG_CONFIG_HOME=%s\nJAVA_HOME=%s\n' "$data" "$conf" "$JAVA_HOME" >> "$GITHUB_ENV"
printf 'DOTNET_ROOT=%s\nDOTNET_CLI_TELEMETRY_OPTOUT=1\nDOTNET_NOLOGO=1\n' "$DOTNET_ROOT" >> "$GITHUB_ENV"
dotnet --version
bin/godot --version
