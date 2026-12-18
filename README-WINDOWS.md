# Guía de Instalación y Solución de Problemas — Windows (GlobalValue)

## 1. Instalación
1. Descarga `GlobalValue-Setup-<version>-x64.exe` desde [GitHub Releases](https://github.com/ryker-ai/globalvalue/releases).
2. Ejecuta el asistente de instalación (crea icono en el menú Inicio, escritorio y desinstalador oficial en *Configuración → Aplicaciones*).

## 2. Aviso de SmartScreen («Windows protegió tu PC»)
Mientras el instalador no esté firmado con un certificado de *Code Signing* de pago (EV o estándar), Windows SmartScreen muestra un aviso preventivo al descargarlo de Internet.

### Solución temporal (parche)
1. En la ventana de SmartScreen, pulsa **Más información**.
2. Pulsa **Ejecutar de todas formas**.

### Solución definitiva (firma automática en CI)
Añade en GitHub Secrets `WINDOWS_CERTIFICATE_PFX` (Base64) y `WINDOWS_CERTIFICATE_PASSWORD`. El workflow firmará automáticamente con `signtool` + timestamp SHA-256 de DigiCert y verificará con `signtool verify /pa /v`.

## 3. Logs y datos locales
- Base de datos: `%APPDATA%\GlobalValue\globalvalue.db`
- Logs: `%APPDATA%\GlobalValue\logs\launcher.log`
