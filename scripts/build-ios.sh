#!/usr/bin/env bash
set -euo pipefail
VERSION="$(tr -d '[:space:]' < VERSION)"
echo "==> Building GlobalValue v${VERSION} for iOS / iPhone (IPA)"
(cd apps/mobile && flutter pub get && flutter build ios --release --no-codesign)
mkdir -p Payload dist/ios
cp -r apps/mobile/build/ios/iphoneos/Runner.app Payload/GlobalValue.app
zip -qr "dist/ios/GlobalValue-${VERSION}-iOS-unsigned.ipa" Payload
rm -rf Payload
echo "==> Built: dist/ios/GlobalValue-${VERSION}-iOS-unsigned.ipa"
