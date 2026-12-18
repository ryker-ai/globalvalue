# Estimación Matemática de 4 Precios — GlobalValue v3.0

Para cada **acción** y cada **ETF**, GlobalValue calcula cuatro referencias transparentes y auditables (`POST /api/v1/valuation/estimate` y `GET /api/v1/analysis/{symbol}`):

1. **Precio Ideal**: valor intrínseco estimado mediante combinación ponderada de métodos aplicables.
2. **Precio Bueno**: `Precio Ideal × (1 − margen de seguridad)` (por defecto 20%, ajustable por el usuario entre 5% y 50%).
3. **Precio Regular / Medio de mercado**: referencia combinada de media histórica 3–5 años y mediana sectorial.
4. **Precio Caro**: `Precio Ideal × (1 + prima de sobrevaloración)` (por defecto 20%, ajustable).

## Metodología para Acciones
- **DCF simplificado (35%)**: proyección de FCF a 5 años + valor terminal con `WACC` y crecimiento `g` ajustables.
- **Múltiplos comparables peer group (30%)**: `EPS × P/E justo sectorial`.
- **Gordon Growth Model (20%)**: `D1 / (r − g)` para empresas con dividendo estable.
- **Número de Graham (15%)**: `√(22.5 × EPS × BVPS)`.
- **Ajustes**: factor de calidad (scoring) y factor de riesgo (beta). Los métodos sin datos se descartan automáticamente con explicación visible; si ninguno aplica, devuelve `insufficient_data`.

## Metodología para ETFs y Fondos
- **NAV ajustado por TER y réplica (45%)**
- **Valoración del índice subyacente por P/E vs media histórica (35%)**
- **Referencia histórica 3–5 años (20%)**

## Semáforo
- **VERDE**: `precio actual ≤ precio bueno` (margen de seguridad).
- **AMARILLO**: entre precio bueno y precio caro (zona neutral).
- **ROJO**: `precio actual ≥ precio caro` (sobrevaloración estadística).

*Aviso legal: estimación matemática informativa, no asesoramiento financiero.*
