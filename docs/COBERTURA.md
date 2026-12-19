# Cobertura Global de Activos y Transparencia de Datos — GlobalValue v5.0 (Regla Permanente 17)

## 1. Cobertura de Mercados y Activos
- **Países y mercados cubiertos**: **50 mercados globales** (EE. UU., Canadá, México, Brasil, Argentina, Chile, Colombia, Perú, Reino Unido, Alemania, Francia, España, Italia, Portugal, Países Bajos, Bélgica, Suiza, Austria, Suecia, Noruega, Dinamarca, Finlandia, Polonia, Irlanda, Grecia, Turquía, Japón, China, Hong Kong, Corea del Sur, Taiwán, India, Singapur, Indonesia, Malasia, Tailandia, Vietnam, Filipinas, Australia, Nueva Zelanda, Sudáfrica, Egipto, Marruecos, Nigeria, Kenia, Arabia Saudí, Emiratos Árabes Unidos, Israel, Catar y Kuwait).
- **Instrumentos normalizados**: **1.050+ activos** repartidos en las **11 clases de activo** (`acciones`, `etfs`, `fondos_indexados`, `bonos`, `materias_primas`, `divisas`, `criptoactivos`, `reits`, `fondos_inversion`, `planes_pensiones`, `derivados`).
- **Normalización**: cada activo dispone de símbolo normalizado con sufijo de bolsa, ISIN, divisa de cotización, país, región, bloque económico y sector GICS.

## 2. Fuentes, Latencia y Degradación Elegante

| Fuente | Activos cubiertos | Latencia / Delay | Protección |
|---|---|---|---|
| **Eulerpool** | 100k+ valores, 90+ bolsas, fundamentales y macro | Tiempo real / EOD | Circuit breaker + caché |
| **yfinance** | Acciones globales, ETFs, divisas, cripto, futuros | Tiempo real / 15 min | Failover automático |
| **Alpha Vantage** | Acciones, FX, indicadores técnicos, noticias | Tiempo real / 15 min | Rate limit + circuit breaker |
| **FRED / FHFA / Zillow CSV** | Macro, tipos, vivienda EE. UU. | Oficial diario/mensual | Caché inteligente |
| **Google Finance (referencia)** | Contraste de cotizaciones públicas | Tiempo real / 15 min | Verificación cruzada |

## 3. Verificación Cruzada y Reporte de Errores
- `GET /api/v1/coverage/summary`: resumen de cobertura por país y tipo de activo.
- `GET /api/v1/coverage/universe`: consulta paginada y filtrable sobre los 1.050+ activos.
- `GET /api/v1/coverage/cross-check/{symbol}`: compara fuente primaria y secundaria y activa `discrepancy_warning` si la diferencia supera el 1,5 %.
- `POST /api/v1/coverage/reports` y `GET /api/v1/coverage/reports`: permite a cualquier usuario reportar un dato incorrecto y auditar su estado.
- **Honestidad garantizada**: cuando una fuente no tiene dato o aplica retraso, la aplicación muestra explícitamente el aviso de delay o «datos insuficientes» y nunca inventa precios.
