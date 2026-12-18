# Guía de Instalación y Solución de Problemas — Linux (GlobalValue)

## 1. Instalación recomendada (`.deb` en Ubuntu / Debian)
```bash
sudo apt update
sudo apt install ./globalvalue_<version>_amd64.deb
```
Esto instala el ejecutable en `/usr/bin/globalvalue` (permisos `755`), el icono oficial y la entrada en el menú *Finanzas → GlobalValue*.

## 2. Ejecución del binario autónomo (`globalvalue`)
Si descargaste el binario suelto y ves «Permiso denegado»:
```bash
chmod +x ./globalvalue
./globalvalue
```

## 3. Dependencias y datos locales
- Dependencias declaradas: `libc6`, `zlib1g` (incluidas de serie en Ubuntu 22.04+ / Debian 12+).
- Si en el futuro usas un `.AppImage` y falta FUSE, ejecútalo con `--appimage-extract-and-run` o instala `libfuse2`.
- Base de datos: `~/.local/share/globalvalue/globalvalue.db`
- Logs: `~/.local/share/globalvalue/logs/launcher.log`
