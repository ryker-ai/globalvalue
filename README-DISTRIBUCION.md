# Guía de Distribución e Instalación — GlobalValue

Esta guía explica cómo descargar, instalar y verificar **GlobalValue** en **Windows**, **macOS**, **Linux** y como **PWA** en cualquier navegador.

---

## 1. Descarga de instaladores oficiales

Descarga el instalador correspondiente a tu sistema operativo desde la última versión publicada en:
- **GitHub Releases**: `https://github.com/ryker-ai/globalvalue/releases`

Cada lanzamiento incluye:
- `GlobalValue-Setup-<version>-x64.exe` (Windows 10/11 64 bits)
- `GlobalValue-<version>-macOS.dmg` (macOS 12+ Apple Silicon / Intel)
- `globalvalue_<version>_amd64.deb` y binario autónomo `globalvalue` (Linux x86_64)
- `SHA256SUMS.txt` (firmas criptográficas de verificación de integridad)

---

## 2. Requisitos mínimos

| Sistema | Requisitos mínimos |
|---|---|
| **Windows** | Windows 10/11 (64 bits), 4 GB RAM, 250 MB de disco |
| **macOS** | macOS 12 Monterey o superior, 4 GB RAM, 250 MB de disco |
| **Linux** | Ubuntu 22.04+ / Debian 12+ / Fedora 39+ (64 bits), 4 GB RAM, 250 MB de disco |
| **Web / PWA** | Chrome, Edge, Safari o Firefox actualizado (funciona sin conexión tras la primera visita) |

No es necesario instalar Python, Node.js ni bases de datos externas: el ejecutable incluye el cliente y el motor local (BFF) integrados.

---

## 3. Instalación paso a paso

### Windows (`.exe`)
1. Descarga `GlobalValue-Setup-<version>-x64.exe`.
2. Haz doble clic y sigue el asistente (crea acceso directo y desinstalador en *Configuración → Aplicaciones*).
3. Abre **GlobalValue** desde el menú Inicio.

### macOS (`.dmg`)
1. Descarga `GlobalValue-<version>-macOS.dmg` y ábrelo.
2. Arrastra **GlobalValue.app** a la carpeta **Aplicaciones**.
3. **Nota de firma Apple [pendiente de certificado Developer ID]**: si el `.dmg` se compila sin certificado Apple Developer ID configurado en GitHub Secrets (`APPLE_ID`, `APPLE_TEAM_ID`, `SIGNING_KEY`), la primera vez haz clic derecho → *Abrir* (o autorízalo en *Ajustes del Sistema → Privacidad y Seguridad*). Para activar firma y notarización automática, configura los secretos en GitHub Actions según [infra/conveyor/conveyor.conf](infra/conveyor/conveyor.conf).

### Linux (`.deb` o binario)
```bash
sudo apt install ./globalvalue_2.0.0_amd64.deb
```
Esto instala el ejecutable en `/usr/bin/globalvalue`, el icono oficial y la entrada en el menú de aplicaciones (*Finanzas → GlobalValue*).

---

## 4. Verificación de integridad (SHA-256)

Descarga `SHA256SUMS.txt` junto al instalador y ejecuta:

- **Linux / macOS**:
  ```bash
  sha256sum -c SHA256SUMS.txt --ignore-missing
  ```
- **Windows (PowerShell)**:
  ```powershell
  Get-FileHash .\GlobalValue-Setup-2.0.0-x64.exe -Algorithm SHA256
  ```
Compara el hash resultante con la línea correspondiente de `SHA256SUMS.txt`. Deben coincidir exactamente.

---

## 5. Actualizaciones y reporte de incidencias

- **Actualizaciones**: las versiones de escritorio comprueban nuevas releases automáticamente (Sparkle en macOS / WinSparkle en Windows) y la PWA se actualiza en segundo plano mediante Service Worker.
- **Incidencias y sugerencias**: abre un issue en `https://github.com/ryker-ai/globalvalue/issues` indicando sistema operativo, versión de GlobalValue y pasos para reproducir el problema.
