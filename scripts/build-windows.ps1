$ErrorActionPreference = "Stop"
$VERSION = (Get-Content VERSION -Raw).Trim()
Write-Host "==> Building GlobalValue v$VERSION for Windows (x64)"
Push-Location apps/mobile
flutter pub get
flutter build web --release
flutter build windows --release
Pop-Location
pyinstaller --onefile --windowed --name globalvalue-bff --distpath dist/bff --add-data "apps/mobile/build/web;web" --add-data "VERSION;." services/bff/desktop_launcher.py
iscc "/DMyAppVersion=$VERSION" infra/packaging/windows/globalvalue.iss
Write-Host "==> Built Windows installer in dist/windows/"
