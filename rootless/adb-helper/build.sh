#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${ANDROID_HOME:?Set ANDROID_HOME to the Android SDK path}"
sdk="$ANDROID_HOME/platforms/android-34/android.jar"
d8="$ANDROID_HOME/build-tools/${BUILD_TOOLS:-36.0.0}/d8"
out=$(mktemp -d)
trap 'rm -f "$out/RtlUsb.class" "$out/classes.dex"; rmdir "$out"' EXIT
javac --release 8 -cp "$sdk" -d "$out" RtlUsb.java
"$d8" --min-api 34 --lib "$sdk" --output "$out" "$out/RtlUsb.class"
jar --create --file rtl8153-usb.jar --no-manifest --date=2026-01-01T00:00:00Z -C "$out" classes.dex
