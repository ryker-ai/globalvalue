# Guía Unificada de Solución de Problemas — GlobalValue

Esta guía resume todos los avisos de seguridad del sistema operativo, cómo distinguir entre un **parche temporal** y la **solución definitiva (firma oficial)**, y cómo verificar que los archivos descargados son auténticos.

## 1. Resumen de avisos por sistema operativo

| Sistema | Aviso habitual | Causa raíz | Parche temporal (usuario) | Solución definitiva (propietario) |
|---|---|---|---|---|
| **macOS** | *«GlobalValue está dañado y no se puede abrir»* | Falta de firma Apple Developer ID + notarización (`com.apple.quarantine`). *(La corrupción técnica de firma al incrustar `globalvalue-bff` ya está corregida en v2.1.1+).* | `xattr -cr /Applications/globalvalue.app` (ver [README-MACOS.md](README-MACOS.md)) | Añadir secretos Apple Developer ID en GitHub Secrets para firma + notarización automática. |
| **Windows** | *«Windows protegió tu PC»* (SmartScreen) | Falta de certificado Code Signing (`.pfx`). | *Más información → Ejecutar de todas formas* (ver [README-WINDOWS.md](README-WINDOWS.md)) | Añadir `WINDOWS_CERTIFICATE_PFX` y `WINDOWS_CERTIFICATE_PASSWORD` en GitHub Secrets. |
| **Android** | *«Play Protect no reconoce esta app»* | Instalación de APK fuera de Google Play Store. | *Más detalles → Instalar de todas formas* (ver [README-ANDROID.md](README-ANDROID.md)) | Añadir `ANDROID_KEYSTORE_BASE64` y publicar el `.aab` en Google Play Console. |
| **iOS / iPhone** | *«Desarrollador no confiable»* / *«No se puede instalar»* | iOS exige firma Apple Developer o distribución por TestFlight/App Store. | Firmar el `.ipa` con AltStore/Sideloadly/Xcode o usar la PWA en Safari (ver [README-IOS.md](README-IOS.md)) | Distribuir vía TestFlight / App Store Connect. |
| **Linux** | *«Permiso denegado»* | Falta permiso de ejecución en binario suelto. | `chmod +x ./globalvalue` o instalar el `.deb` (ver [README-LINUX.md](README-LINUX.md)) | Usar siempre el paquete oficial `.deb`. |

## 2. Verificación de integridad (antes de abrir cualquier archivo)
Comprueba siempre `SHA256SUMS.txt` descargado de la misma Release:
- **macOS / Linux**: `sha256sum -c SHA256SUMS.txt --ignore-missing`
- **Windows (PowerShell)**: `Get-FileHash .\GlobalValue-Setup-<version>-x64.exe -Algorithm SHA256`

## 3. Cómo reportar una incidencia
Abre un issue en `https://github.com/ryker-ai/globalvalue/issues` incluyendo:
1. Sistema operativo y arquitectura (ej. macOS Sonoma Apple Silicon / Windows 11 x64).
2. Versión exacta de GlobalValue (`v2.1.1` o superior).
3. Contenido de `launcher.log` (sin incluir datos personales).
4. Captura de pantalla del error.
