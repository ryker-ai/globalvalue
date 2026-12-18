#!/usr/bin/env bash
set -euo pipefail
VERSION="$(tr -d '[:space:]' < VERSION)"
echo "==> Building GlobalValue v${VERSION} for Android (APK + AAB)"
(cd apps/mobile && flutter pub get && flutter build apk --release && flutter build appbundle --release)
mkdir -p dist/android
cp apps/mobile/build/app/outputs/flutter-apk/app-release.apk "dist/android/GlobalValue-${VERSION}-Android.apk"
cp apps/mobile/build/app/outputs/bundle/release/app-release.aab "dist/android/GlobalValue-${VERSION}-Android.aab"
echo "==> Built Android packages in dist/android/"
