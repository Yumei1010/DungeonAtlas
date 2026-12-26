#!/usr/bin/env bash
# Decrypt only on the build runner, outside the checkout. Keep logs free of key material.
set -euo pipefail
set +x
umask 077
: "$RUNNER_TEMP" "$GITHUB_RUN_NUMBER" "$ATLAS_SIGNING_PASSPHRASE"
[[ $GITHUB_RUN_NUMBER =~ ^[0-9]{1,8}$ ]] || exit 1
work=$(mktemp -d "$RUNNER_TEMP/atlas-sign.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -m 700 "$work/gnupg"
printf '%s\n' "$ATLAS_SIGNING_PASSPHRASE" | gpg --homedir "$work/gnupg" --no-autostart \
    --batch --quiet --pinentry-mode loopback --no-symkey-cache --passphrase-fd 0 \
    --output "$work/material" --decrypt .github/signing/android-test.gpg
unset ATLAS_SIGNING_PASSPHRASE
# The encrypted record is a single line, with or without a trailing newline.
IFS=. read -r pass data < "$work/material" || [[ -n "$data" ]]
rm -f "$work/material"
[[ -n "$pass" && -n "$data" ]] || { echo 'Invalid signing secret.' >&2; exit 1; }
if [[ "$GITHUB_ACTIONS" == true ]]; then
    printf '::add-mask::%s\n::add-mask::%s\n' "$pass" "$data"
fi
printf '%s' "$data" | base64 --decode > "$work/atlas.p12"
unset data
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$work/atlas.p12"
export GODOT_ANDROID_KEYSTORE_RELEASE_USER=atlas
export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD="$pass"
unset pass
# Keep the package upgradable from the original versionCode 1.
code=$((1000 + GITHUB_RUN_NUMBER))
sed -i "s/^version\/code=.*/version\/code=$code/" export_presets.cfg
bash tools/export_android.sh
unset GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD
apk=build/DungeonAtlas-arm64.apk
fingerprint=6fa713c09f6dbda88166bbdd65d37a0969add4c4115e131f45c19df169de4bac
apksigner verify --print-certs "$apk" > "$work/cert"
grep -Fx "Signer #1 certificate SHA-256 digest: $fingerprint" "$work/cert"
aapt dump badging "$apk" > "$work/info"
grep -F "versionCode='$code'" "$work/info"
for file in fonts/noto.*.bin; do
    unzip -p "$apk" "assets/$file" | cmp - "$file"
done
