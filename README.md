# GlobalValue

Plataforma multiplataforma de inversión en valor, predicción probabilística de activos, inteligencia geopolítica y gestión de cartera.

## Principio rector: Probabilidad, no certeza

Toda predicción producida por **GlobalValue** es una distribución probabilística `(P10, P50, P90)` acompañada de:
- Probabilidad direccional
- Volatilidad anualizada y escenario de máximo drawdown
- Métricas de backtesting rodante a 24 meses (`MAE`, `MAPE`, `RMSE`, cobertura empírica `P10–P90` con objetivo ~80%)
- Calibración conformal cuando la cobertura empírica se desvía > 10 puntos porcentuales
- Guardrail estricto: cuando el histórico o la confianza son insuficientes, la salida es `datos insuficientes` y **nunca** una cifra fabricada.

## Arquitectura del Monorepo

```text
globalvalue/
├── apps/
│   ├── mobile/              # Flutter 5 targets (Android, iOS, macOS, Windows, Web)
│   └── web-pwa/             # Configuración y entrypoint PWA (Firebase Hosting)
├── packages/
│   ├── core_domain/         # Entidades Dart, validadores probabilísticos y reglas de dominio
│   ├── data_sources/        # Conectores Python (Eulerpool, AV, FMP, yfinance, FRED, FHFA, RentCast, Zillow, GDELT, Horizon, biquote, FXMacroData, NewsAPI, AKShare)
│   ├── prediction_engine/   # Chronos-3 / Chronos-2 / Kronos / t0 + calibración conformal + backtesting 24m
│   ├── portfolio_engine/    # skfolio (MeanRisk, CVaR, Risk Parity, MaxDiv, HRP, HERC, NCO) + walk-forward + rebalanceo
│   ├── drive_sync/          # Google Drive appDataFolder (AES-256, local-first, newerWins + SHA-256)
│   └── shared_ui/           # Gráficos de abanico probabilístico (P10–P90), termómetro Horizon, badges de explicabilidad
├── services/
│   ├── bff/                 # FastAPI BFF (API keys en servidor, caché, scoring Buffett/dividendos, señales condicionales, optimización)
│   └── cron/                # Pipelines programados (02:00/03:00/04:00 UTC, 15m, 6h, backtest dominical) + triggers reactivos
├── infra/
│   ├── docker/              # Dockerfile y docker-compose
│   ├── ci/                  # GitHub Actions (matriz 5 plataformas + Conveyor + Firebase Hosting)
│   ├── firebase/            # firebase.json (rewrites SPA + caché)
│   └── conveyor/            # conveyor.conf (MSIX, DMG + notarización + Sparkle/WinSparkle)
└── docs/                    # Arquitectura, despliegue y guía operativa
```

## Inicio rápido

### 1. Backend / BFF y motores Python
```bash
make install-py
make test-py
make run-bff
```

### 2. Cliente Flutter (Android, iOS, macOS, Windows, Web/PWA)
```bash
make test-flutter
make build-web
```

### 3. Despliegue
Consulta [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) para los comandos exactos de Firebase Hosting, Conveyor (Windows/macOS/Linux), Cloud Run y Cloud Scheduler.
