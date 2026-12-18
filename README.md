# GlobalValue

Plataforma multiplataforma de inversión en valor, predicción probabilística de activos, inteligencia geopolítica y gestión de cartera.

## Principio rector: Probabilidad, no certeza

Toda predicción producida por **GlobalValue** es una distribución probabilística `(P10, P50, P90)` acompañada de probabilidad direccional, volatilidad, escenario de máximo drawdown, backtesting rodante a 24 meses (`MAE`, `MAPE`, `RMSE`, cobertura `P10–P90` ~80%) y calibración conformal. Cuando no hay datos suficientes, muestra explícitamente `datos insuficientes` y nunca inventa cifras.

## Instalación para usuarios finales

Descarga el instalador para tu sistema operativo desde [GitHub Releases](https://github.com/ryker-ai/globalvalue/releases) y consulta la guía completa paso a paso en [README-DISTRIBUCION.md](README-DISTRIBUCION.md):
- **Windows**: `GlobalValue-Setup-<version>-x64.exe` (incluye icono, desinstalador y BFF integrado)
- **macOS**: `GlobalValue-<version>-macOS.dmg` (app + BFF integrado)
- **Linux**: `globalvalue_<version>_amd64.deb` o binario autónomo `globalvalue`
- **Web / PWA**: instalable desde el navegador con soporte sin conexión

## Arquitectura del Monorepo

```text
globalvalue/
├── apps/mobile/              # Cliente Flutter multiplataforma (Android, iOS, macOS, Windows, Web/PWA)
├── packages/
│   ├── core_domain/          # Modelos Dart y guardrails probabilísticos (§0)
│   ├── data_sources/         # Conectores gratuitos sin tarjeta (Eulerpool, Alpha Vantage, FMP, yfinance, FRED, FHFA, Zillow CSV, GDELT, Horizon, biquote)
│   ├── prediction_engine/    # Chronos-3 / Kronos / t0 + calibración conformal + backtesting 24m + vivienda SHAP
│   ├── portfolio_engine/     # Optimización skfolio (MeanRisk, Min CVaR, Risk Parity, MaxDiv, HRP, HERC, NCO) + walk-forward
│   ├── drive_sync/           # Backup cifrado AES-256 en Google Drive (drive.appdata) + newerWins
│   └── shared_ui/            # Fan chart P10–P90, TradingView v4 bridge, termómetro Horizon, esqueletos y accesibilidad WCAG 2.1 AA
├── services/
│   ├── bff/                  # FastAPI BFF (GZip, rate limiting, circuit breaker, /metrics, OpenAPI /docs, SQLite, RGPD) + desktop_launcher.py
│   └── cron/                 # Tareas programadas y triggers reactivos
├── infra/                    # Docker, Firebase Hosting, Conveyor, Inno Setup, Linux .desktop
├── .github/workflows/        # ci-cd.yml (5 targets) y release-desktop.yml (releases v*.*.* con SHA256SUMS.txt)
└── docs/                     # Guía de despliegue (DEPLOYMENT.md)
```

## Desarrollo local y pruebas

```bash
# Backend / BFF y motores Python
make install-py
make test-py
make run-bff         # OpenAPI interactiva en http://localhost:8080/docs

# Cliente Flutter
make test-flutter
make build-web
```

## Contribución e incidencias

- Consulta [CHANGELOG.md](CHANGELOG.md) para el historial de versiones.
- Reporta errores o propuestas en [GitHub Issues](https://github.com/ryker-ai/globalvalue/issues).
