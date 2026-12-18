#!/usr/bin/env bash
set -euo pipefail
VERSION="$(tr -d '[:space:]' < VERSION)"
echo "==> Building GlobalValue v${VERSION} for Linux (amd64)"
(cd apps/mobile && flutter pub get && flutter build web --release)
pyinstaller --onefile --name globalvalue --distpath dist/linux --add-data "apps/mobile/build/web:web" --add-data "VERSION:." services/bff/desktop_launcher.py
chmod 755 dist/linux/globalvalue
mkdir -p pkg/DEBIAN pkg/usr/bin pkg/usr/share/applications pkg/usr/share/icons/hicolor/512x512/apps
cp dist/linux/globalvalue pkg/usr/bin/globalvalue
cp infra/packaging/linux/globalvalue.desktop pkg/usr/share/applications/globalvalue.desktop
cp apps/mobile/web/icons/Icon-512.png pkg/usr/share/icons/hicolor/512x512/apps/globalvalue.png
cat <<EOF > pkg/DEBIAN/control
Package: globalvalue
Version: ${VERSION}
Section: finance
Priority: optional
Architecture: amd64
Depends: libc6, zlib1g
Maintainer: GlobalValue <soporte@globalvalue.app>
Description: GlobalValue — Inversión en valor y predicción probabilística
EOF
dpkg-deb --build pkg "dist/linux/globalvalue_${VERSION}_amd64.deb"
rm -rf pkg
echo "==> Built: dist/linux/globalvalue_${VERSION}_amd64.deb"
