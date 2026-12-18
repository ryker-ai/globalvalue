# Guía de Distribución e Instalación — GlobalValue (5 Plataformas)

Esta guía explica cómo descargar, instalar y verificar **GlobalValue** en **Windows**, **macOS**, **Linux**, **Android**, **iOS (iPhone)** y **Web/PWA**.

---

## 1. Descarga de instaladores oficiales

Descarga el paquete correspondiente desde la última versión publicada en:
- **GitHub Releases**: `https://github.com/ryker-ai/globalvalue/releases`

Cada lanzamiento incluye:
- **Windows**: `GlobalValue-Setup-<version>-x64.exe`
- **macOS**: `GlobalValue-<version>-macOS.dmg`
- **Linux**: `globalvalue_<version>_amd64.deb` y binario autónomo `globalvalue`
- **Android**: `GlobalValue-<version>-Android.apk` (instalación directa) y `GlobalValue-<version>-Android.aab` (Google Play)
- **iOS (iPhone)**: `GlobalValue-<version>-iOS-unsigned.ipa` (listo para firmar vía Xcode / TestFlight / AltStore / Sideloadly)
- **Integridad**: `SHA256SUMS.txt`

---

## 2. Requisitos mínimos

| Plataforma | Requisitos mínimos |
|---|---|
| **Windows** | Windows 10/11 (64 bits), 4 GB RAM, 250 MB de disco |
| **macOS** | macOS 12 Monterey o superior, 4 GB RAM, 250 MB de disco |
| **Linux** | Ubuntu 22.04+ / Debian 12+ / Fedora 39+ (64 bits), 4 GB RAM, 250 MB de disco |
| **Android** | Android 8.0 (API 26) o superior, 100 MB libres |
| **iOS (iPhone)** | iOS 13.0 o superior, 100 MB libres |
| **Web / PWA** | Chrome, Safari, Edge o Firefox actualizado (funciona sin conexión tras la primera visita) |

---

## 3. Instalación paso a paso

### Windows (`.exe`)
1. Descarga `GlobalValue-Setup-<version>-x64.exe` y sigue el asistente (crea acceso directo, menú Inicio y desinstalador).
2. Al abrir **GlobalValue**, el motor local integrado arranca automáticamente en `127.0.0.1:18080`.

### macOS (`.dmg`)
1. Abre `GlobalValue-<version>-macOS.dmg` y arrastra **GlobalValue.app** a **Aplicaciones**.
2. **Firma Apple [pendiente de certificado Developer ID]**: si el `.dmg` se generó sin `APPLE_SIGNING_IDENTITY` en GitHub Secrets, la primera vez haz clic derecho → *Abrir*.

### Linux (`.deb` o binario)
```bash
sudo apt install ./globalvalue_<version>_amd64.deb
```

### Android (`.apk` / `.aab`)
- **Instalación directa en tu móvil**: descarga `GlobalValue-<version>-Android.apk`, ábrelo y permite *Instalar aplicaciones de origen desconocido* si Android lo solicita.
- **Publicación en Google Play Store**: sube `GlobalValue-<version>-Android.aab` a Google Play Console (firmado con tu Upload Keystore).

### iOS / iPhone (`.ipa`)
- **Sin cuenta Apple Developer de pago (pruebas en tu iPhone)**: descarga `GlobalValue-<version>-iOS-unsigned.ipa` e instálalo firmándolo con tu Apple ID gratuito mediante **AltStore**, **Sideloadly** o **Xcode** (*Window → Devices and Simulators*).
- **Con cuenta Apple Developer (TestFlight / App Store)**: configura el certificado *Apple Distribution* y el *Provisioning Profile* en Xcode o en GitHub Secrets para firmar y subir el `.ipa` a App Store Connect.
- **Alternativa inmediata sin firma en iPhone**: abre la PWA en Safari y pulsa **Compartir → Añadir a pantalla de inicio**.

---

## 4. Verificación de integridad (SHA-256)

```bash
sha256sum -c SHA256SUMS.txt --ignore-missing
```
En Windows PowerShell:
```powershell
Get-FileHash .\GlobalValue-Setup-2.1.0-x64.exe -Algorithm SHA256
```

---

## 5. Reporte de incidencias

Abre un issue en `https://github.com/ryker-ai/globalvalue/issues` indicando plataforma, versión de GlobalValue y pasos para reproducir el problema.
