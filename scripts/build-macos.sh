#!/usr/bin/env bash
set -euo pipefail
VERSION="$(tr -d '[:space:]' < VERSION)"
ARCH="$(uname -m)"
echo "==> Building GlobalValue v${VERSION} for macOS (${ARCH})"
(cd apps/mobile && flutter pub get && flutter build web --release && flutter build macos --release)
pyinstaller --onefile --windowed --name globalvalue-bff --distpath dist/bff --add-data "apps/mobile/build/web:web" --add-data "VERSION:." services/bff/desktop_launcher.py
APP="apps/mobile/build/macos/Build/Products/Release/globalvalue.app"
cp dist/bff/globalvalue-bff "${APP}/Contents/MacOS/"
chmod +x "${APP}/Contents/MacOS/globalvalue-bff"
if [ -n "${APPLE_SIGNING_IDENTITY:-}" ]; then
  codesign --deep --force --options runtime --timestamp --sign "$APPLE_SIGNING_IDENTITY" "$APP"
else
  codesign --deep --force --sign - "$APP"
fi
codesign --verify --deep --strict --verbose=2 "$APP"
mkdir -p dist/macos
DMG="dist/macos/GlobalValue-${VERSION}-macOS-${ARCH}.dmg"
hdiutil create -volname "GlobalValue" -srcfolder "$APP" -ov -format UDZO "$DMG"
echo "==> Built: ${DMG}"
