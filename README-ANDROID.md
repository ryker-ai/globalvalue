# Guía de Instalación y Solución de Problemas — Android (GlobalValue)

## 1. Instalación directa (`.apk`)
1. Descarga `GlobalValue-<version>-Android.apk` desde [GitHub Releases](https://github.com/ryker-ai/globalvalue/releases).
2. Ábrelo desde *Archivos* o *Descargas*. Si Android lo pide, activa **Permitir desde esta fuente**.

## 2. Aviso de Google Play Protect («Play Protect no reconoce esta app»)
El APK de GlobalValue está compilado en modo release (`isDebuggable = false`) y verificado con `apksigner verify`, pero toda app instalada fuera de Google Play Store muestra un aviso preventivo de Play Protect hasta ser publicada en Play Store.

### Cómo permitir la instalación
- Pulsa **Más detalles → Instalar de todas formas**.

### Solución definitiva (firma propia + Google Play)
1. Configura en GitHub Secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` y `ANDROID_KEY_PASSWORD`.
2. Sube `GlobalValue-<version>-Android.aab` a **Google Play Console**.
