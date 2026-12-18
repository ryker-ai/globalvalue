# Guía de Instalación y Solución de Problemas — iOS / iPhone (GlobalValue)

## 1. Por qué iOS muestra «Desarrollador no confiable» o «No se puede instalar»
Apple bloquea la instalación directa de archivos `.ipa` en iPhone salvo que estén firmados con un **certificado Apple Developer** y un **Provisioning Profile** válidos (o distribuidos mediante **TestFlight** / **App Store**).

## 2. Opciones de instalación actuales
1. **Con tu Apple ID gratuito (pruebas en tu iPhone)**:
   - Descarga `GlobalValue-<version>-iOS-unsigned.ipa` desde [GitHub Releases](https://github.com/ryker-ai/globalvalue/releases).
   - Fírmalo e instálalo con **AltStore**, **Sideloadly** o **Xcode** (*Window → Devices and Simulators*).
   - En el iPhone, ve a *Ajustes → General → VPN y gestión de dispositivos* y pulsa **Confiar**.
2. **Sin necesidad de firma ni ordenador (PWA en Safari)**:
   - Abre la PWA de GlobalValue en Safari → **Compartir → Añadir a pantalla de inicio**.
3. **Solución definitiva (TestFlight / App Store)**:
   - Con cuenta Apple Developer (99 USD/año), firma y sube el proyecto desde Xcode o GitHub Actions a **App Store Connect / TestFlight**, que gestiona la firma de forma automática para todos los usuarios.
