# Tiempo Real: Cotizaciones y Gráficos — GlobalValue v3.0

## Arquitectura
- **Streaming WebSocket**: `WS /api/v1/quotes/stream?symbols=MSFT,V,VWCE.DE,SPY&interval=2.0`
- **REST por lotes (50+ activos simultáneos)**: `GET /api/v1/quotes/batch?symbols=...`
- **Cotización individual**: `GET /api/v1/quotes/{symbol}`
- **Gráfico histórico + último tick en vivo**: `GET /api/v1/charts/{symbol}`
- **Sin caché en tiempo real**: el middleware del BFF y `firebase.json` establecen `Cache-Control: no-store, no-cache, must-revalidate` en `/api/v1/quotes/*`, `/api/v1/charts/*` y `/api/v1/stream/*`.

## Fuentes y latencia real
- **Eulerpool / Alpha Vantage** (con API key en BFF): cotizaciones live sin retraso artificial.
- **yfinance** (failover sin API key): retraso típico de ~15 minutos, mostrado explícitamente en UI (`delay_warning: "Datos con 15 min de retraso"`).
- **Estado de mercado**: cálculo automático `OPEN` / `CLOSED` por país y bolsa (24/7 en criptoactivos, 24/5 en divisas/materias primas, horario bursátil UTC en acciones y ETFs).
- **Acciones y ETFs unificados**: ambos usan exactamente los mismos endpoints de streaming, batch y velas.
