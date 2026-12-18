# Guía de Instalación y Solución de Problemas — macOS (GlobalValue)

## 1. Instalación normal
1. Descarga `GlobalValue-<version>-macOS-arm64.dmg` desde [GitHub Releases](https://github.com/ryker-ai/globalvalue/releases).
2. Abre el `.dmg` y arrastra **GlobalValue** a la carpeta **Aplicaciones** (`/Applications`).

## 2. ¿Por qué aparece «"GlobalValue" está dañado y no se puede abrir»?
Este mensaje es un aviso de **macOS Gatekeeper** cuando una aplicación se descarga desde Internet y **no está firmada y notarizada con un certificado de pago Apple Developer ID** (`com.apple.quarantine`). El archivo **no está corrupto** (puedes comprobarlo con `SHA256SUMS.txt`).

### Comprobación técnica (opcional)
```bash
spctl -a -vvv -t exec /Applications/globalvalue.app
```

### Solución temporal (parche mientras no exista certificado Apple Developer ID)
Si descargaste la versión sin firma Developer ID, ejecuta en Terminal tras copiar la app a `/Applications`:
```bash
xattr -cr /Applications/globalvalue.app
```
Después ábrela normalmente. *(Nota: `xattr -cr` elimina únicamente la etiqueta de cuarentena de descarga; es un parche temporal, no la solución definitiva).*

### Solución definitiva (firma y notarización automática en CI)
Cuando el propietario añada estos secretos en **GitHub → Settings → Secrets → Actions**, el workflow `release-desktop.yml` firmará, notarizará y grapará el `.dmg` automáticamente sin volver a mostrar ningún aviso:
- `APPLE_CERTIFICATE_P12` (certificado *Developer ID Application* en Base64)
- `APPLE_CERTIFICATE_PASSWORD`
- `APPLE_SIGNING_IDENTITY` (ej. `Developer ID Application: Nombre (TEAMID)`)
- `APPLE_ID`, `APPLE_APP_SPECIFIC_PASSWORD`, `APPLE_TEAM_ID`

## 3. Logs locales para soporte
`~/Library/Application Support/GlobalValue/logs/launcher.log`
