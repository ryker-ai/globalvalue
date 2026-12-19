# Changelog — GlobalValue

Todos los cambios relevantes de **GlobalValue** se documentan en este archivo siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Versionado Semántico](https://semver.org/).

## [5.0.0] - 2026-12-19
### Añadido
- **Cartera de inversión completamente editable (Regla 15)**: [portfolio_manager.py](services/bff/app/portfolio_manager.py) con múltiples carteras (`POST/GET/PATCH/DELETE/duplicate`), edición en línea y masiva (`bulk-edit`), movimiento de activos entre carteras, operaciones (`buy`, `sell`, `dividend`, `split`, `rights_issue`, `adjustment`), pila de **deshacer (`undo`)**, auditoría completa, importación/exportación CSV/Excel/JSON/HTML + plantilla descargable y recálculo en tiempo real verificado con **500+ activos**.
- **Rentabilidad editable y simulable (Regla 16)**: [returns_engine.py](services/bff/app/returns_engine.py) con rentabilidad diaria/semanal/mensual/trimestral/anual/total/TWR/MWR, desglose por activo/sector/país/divisa/estilo/factor, atribución, benchmarks, simulador con hipótesis visibles (optimista/base/pesimista + **Monte Carlo P5–P95** + impacto de comisiones, impuestos, inflación y FX), motor **What-If** y guardado/comparación/exportación de escenarios.
- **Cobertura total de activos con verificación cruzada (Regla 17)**: [coverage_engine.py](services/bff/app/coverage_engine.py) y [COBERTURA.md](docs/COBERTURA.md) con **1.050+ activos normalizados** en **50 países** y las **11 clases de activo**, verificación cruzada multifuente (`GET /api/v1/coverage/cross-check/{symbol}`) y sistema de reporte de datos incorrectos (`POST/GET /api/v1/coverage/reports`).
- **Aprendizaje continuo de estrategias para batir el mercado (Regla 18)**: [learning_engine.py](services/bff/app/learning_engine.py) con base de conocimiento trazable (estrategias, grandes inversores, sesgos cognitivos y errores comunes), ingesta validada, lecciones diarias/semanales, explicaciones contextuales por activo, diagnóstico de cartera frente a benchmarks y grandes inversores (Buffett/Graham/Munger), progreso del usuario y **Modo Aprendizaje** integrado en la IA conversacional (`ai_assistant.py` y Flutter `Ctrl+I`).
- **Bucle de excelencia profesional (Regla 19)**: [excellence_engine.py](services/bff/app/excellence_engine.py) (`GET /api/v1/excellence/audit`) con auditoría automatizada de criterios de excelencia y priorización de gaps.

## [3.1.0] - 2026-12-18
### Añadido
- **IA Conversacional sin restricciones innecesarias (Regla 4)**: motor [ai_assistant.py](services/bff/app/ai_assistant.py) con 10 modos + detección automática, contexto en tiempo real de cartera y activo visualizado, proveedores OpenAI-compatible (DeepSeek/OpenAI/Groq/Mistral) + analista cuantitativo local, streaming SSE (`POST /api/v1/ai/chat/stream`), limpieza PII/secretos, compactación, RGPD (`GET/DELETE /api/v1/ai/conversations`) y modal accesible en Flutter (`Ctrl+I` / botón IA).
- **Vía libre creativa e ideas adicionales (Reglas 6 y 7)**: simulador FIRE (`POST /api/v1/simulators/fire`), matriz de sensibilidad DCF 3×3 (`GET /api/v1/valuation/sensitivity/{symbol}`), conversor multi-divisa (`GET /api/v1/fx/convert`) y descubrimiento «activos parecidos» (`GET /api/v1/assets/{symbol}/similar`).
- **Testeo reforzado (Regla 2 y 12)**: test de carga con **120 activos simultáneos** en tiempo real y batería completa de pruebas de IA conversacional en `tests/test_v31_ai_and_rules.py`.

## [3.0.0] - 2026-12-18
### Añadido
- **Categorización global de activos (Bloque 2)**: 11 tipos de activo y 20+ países con filtros combinables GICS, estilo, factor, liquidez, temática y metadatos completos de ETFs (NAV, TER, AUM, réplica, distribución, domicilio, emisor) en `/api/v1/assets` y `/api/v1/assets/categories`.
- **Análisis profesionales y estimación matemática de 4 precios (Bloques 3 y 8)**: cálculo auditable de *Precio Ideal*, *Precio Bueno*, *Precio Regular* y *Precio Caro* con semáforo (`VERDE`/`AMARILLO`/`ROJO`) e hipótesis ajustables por el usuario (`WACC`, `g`, margen de seguridad) tanto para **acciones** (DCF + Graham + Múltiplos + Gordon + calidad/riesgo) como para **ETFs** (NAV + TER + índice subyacente) en `/api/v1/valuation/estimate` y `/api/v1/analysis/{symbol}`, más RSI, MACD, SMA 50/100/200, Bollinger, ATR, Sharpe, Sortino, Calmar y simulador DRIP 10a.
- **Suite de inversor profesional y 10 categorías de sugerencias (Bloques 4 y 6)**: 7 carteras modelo (Buffett, Graham, Lynch, Greenblatt, Klarman, Marks, Jubilación), seguimiento de tesis (`/api/v1/theses`), análisis de desviaciones con semáforo (`/api/v1/portfolio/deviations`), comparador de hasta 5 activos (`/api/v1/compare`), simulador Monte Carlo de jubilación/DCA (`/api/v1/simulators/retirement`), estimador fiscal por país (`/api/v1/tax/estimate`) y 10 categorías de sugerencias (`/api/v1/suggestions`).
- **Actualización obligatoria desde GitHub (Bloque 5)**: `GET /api/v1/updater/check`, verificación `SHA256SUMS.txt` obligatoria, integración en `desktop_launcher.py` y generación automática de **`latest.json`** en cada Release.
- **Tiempo real unificado (Bloque 7)**: WebSocket `WS /api/v1/quotes/stream`, REST por lotes para 50+ activos `/api/v1/quotes/batch`, `/api/v1/quotes/{symbol}`, `/api/v1/charts/{symbol}`, estado de mercado abierto/cerrado, aviso explícito de retraso y `Cache-Control: no-store` en BFF y Firebase Hosting.

## [2.1.2] - 2026-12-18
### Corregido
- **Windows (`--windowed` PyInstaller)**: corregido el crash en el arranque de `globalvalue-bff.exe` cuando `sys.stdout`/`sys.stderr` son `None` bajo `--windowed` mediante `_ensure_stdio()` + `uvicorn.run(..., log_config=None)` (verificado por smoke test real en runner Windows).

## [2.1.1] - 2026-12-18
### Corregido
- **macOS (error «está dañado»)**: corregida la corrupción de firma de código al incrustar `globalvalue-bff` en `globalvalue.app/Contents/MacOS/` mediante re-firma obligatoria (`codesign --deep --force` + `codesign --verify --deep --strict`) y pipeline completo de notarización (`notarytool` + `stapler` + `spctl`) condicionado a GitHub Secrets.
- **Android (Play Protect / firma release)**: configurada `signingConfigs.release` en `build.gradle.kts` (`isDebuggable = false`) con verificación `apksigner verify` en CI (sin firma debug).
- **Windows**: `globalvalue-bff.exe` compilado con `--windowed` (sin ventana negra de consola), firma condicional `signtool` con timestamp SHA-256 y smoke test en vivo en runner Windows.
- **Linux**: añadidas dependencias explícitas (`libc6, zlib1g`) en `.deb`, permisos `755` y smoke test en vivo del binario compilado.
- **Persistencia escritorio**: `desktop_launcher.py` guarda ahora la base SQLite en la ruta persistente del usuario por SO (`%APPDATA%`, `~/Library/Application Support`, `~/.local/share`), espera a `/health` antes de abrir el navegador y maneja `SIGTERM`/`SIGINT`.

### Añadido
- Archivo único de versión `VERSION` + `services/bff/app/version.py`.
- Scripts de compilación local reutilizables en `scripts/build-{macos,windows,linux,android,ios}.*`.
- Guías específicas de solución de problemas por SO (`README-MACOS.md`, `README-WINDOWS.md`, `README-ANDROID.md`, `README-IOS.md`, `README-LINUX.md`, `README-SOLUCION-PROBLEMAS.md`).

## [2.1.0] - 2026-12-18
### Añadido
- **Android (`.apk` + `.aab`)**: configurados permisos `INTERNET` y `ACCESS_NETWORK_STATE`, nombre oficial `GlobalValue` y generación automática en GitHub Releases (`GlobalValue-2.1.0-Android.apk` instalable directo y `.aab` para Google Play).
- **iOS / iPhone (`.ipa`)**: configurados `CFBundleDisplayName=GlobalValue`, `NSFaceIDUsageDescription`, `ITSAppUsesNonExemptEncryption=false` y generación automática de `GlobalValue-2.1.0-iOS-unsigned.ipa` en GitHub Releases.
- **Verificación de las 5 plataformas**: `release-desktop.yml` ahora verifica `.exe`, `.dmg`, `.deb`, `.apk`, `.aab` y `.ipa` + `SHA256SUMS.txt` antes de publicar cada Release.

## [2.0.1] - 2026-12-18
### Corregido
- **CI/CD**: corregida expresión inválida de `secrets` en `.github/workflows/ci-cd.yml` y añadido caché de dependencias `pip`.
- **Escritorio integrado (Windows / macOS / Linux)**: añadido `DesktopBffManager` para arrancar automáticamente el sidecar `globalvalue-bff` en `127.0.0.1:18080` desde Flutter Desktop y configurado URL relativa same-origin en Web/PWA.
- **Versionado dinámico en instaladores**: parametrizado `MyAppVersion` en Inno Setup (`globalvalue.iss`) y paquete `.deb` de Linux desde la etiqueta Git.
- **Formularios**: añadida validación en lenguaje llano al diálogo de alta/edición de posiciones de cartera.

### Añadido
- **Logs estructurados en lanzador de escritorio** (`services/bff/desktop_launcher.py` → archivo local `launcher.log` en JSON).
- **Consentimiento RGPD persistente**: `GET/POST /api/v1/gdpr/consent` en SQLite + control en Ajustes.
- **Guía de usuario final descargable/imprimible**: `GET /api/v1/docs/user-guide.html` accesible desde la aplicación.
- **Mecanismo de reporte de incidencias y versión visible (`v2.0.1`)** en Ajustes.
- **Verificación estricta de artefactos** en `release-desktop.yml` (comprobación de `.exe`, `.dmg`, `.deb` y `sha256sum -c SHA256SUMS.txt` antes de publicar la Release).

## [2.0.0] - 2026-12-18
### Añadido
- **Fase 2 (UX, PWA y BFF)**: compresión GZip, cabeceras de seguridad, rate limiting, logs JSON, `/metrics`, circuit breaker, errores llanos, manifest PWA oficial, splash instantáneo, `beforeinstallprompt`, `SkeletonCard`, `EmptyStateCard`, `OfflineModeBanner`, `NavigationRail` responsive.
- **Fase 3 (Herramientas de valor)**: búsqueda global `Ctrl+K`, atajos `?`, favoritos, actividad reciente, onboarding de 2 pasos, exportación CSV/HTML/iCal, importación CSV con detección de duplicados, vistas guardadas, automatizaciones, notas, webhooks, alto contraste, escalado de texto, reducción de movimiento y borrado RGPD Art. 17.
- **Fase 4 (Distribución multiplataforma)**: lanzador integrado, instalador Windows Inno Setup, `.dmg` macOS, `.deb` Linux, workflow `release-desktop.yml` y `README-DISTRIBUCION.md`.

## [1.1.0] - 2026-12-18
### Cambiado
- Eliminado **RentCast** (reemplazado por FRED Case-Shiller + FHFA HPI + Zillow Research CSV sin tarjeta).
- Conectados en vivo **Eulerpool** y **Alpha Vantage** con verificación HTTP 200.

## [1.0.0] - 2026-12-18
### Añadido
- Monorepo inicial GlobalValue (Flutter 5 targets, FastAPI BFF, Chronos-3/conformal/backtest 24m, `skfolio`, Drift 20 tablas, Google Drive `drive.appdata` AES-256).
