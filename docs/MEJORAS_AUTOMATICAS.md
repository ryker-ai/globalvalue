# Registro de Mejoras Automáticas y Vía Libre Creativa (Reglas 5, 6 y 7)

## Iteración v3.1.0 (2026-12-18)
### Mejoras incorporadas por iniciativa propia (cumpliendo todos los filtros de calidad)
1. **Simulador de Independencia Financiera (FIRE)** (`POST /api/v1/simulators/fire`): calcula el patrimonio objetivo (`gastos_anuales / tasa_retiro`), porcentaje de progreso actual, años restantes y año estimado de independencia financiera.
2. **Matriz de sensibilidad DCF 3×3 (`WACC × crecimiento g`) + escenarios Pesimista/Base/Optimista** (`GET /api/v1/valuation/sensitivity/{symbol}`): permite auditar visualmente cómo cambia el valor intrínseco ante cambios macroeconómicos.
3. **Conversor multi-divisa transparente** (`GET /api/v1/fx/convert`): soporta 17 divisas principales con tipo de cambio visible.
4. **Descubrimiento «Activos parecidos a este»** (`GET /api/v1/assets/{symbol}/similar`): encuentra alternativas comparables por clase de activo, sector GICS, estilo y región.

### Verificación de filtros de calidad
- Regresión: todas las pruebas existentes (`test_globalvalue.py` + `test_v30_exhaustive.py`) siguen en verde.
- Cobertura: todas las mejoras nuevas tienen pruebas dedicadas en `tests/test_v31_ai_and_rules.py`.
- Rendimiento: carga de **120 activos simultáneos** en `/api/v1/quotes/batch` verificada por debajo de 1.5 s.
- Coste: cero dependencias nuevas ni costes recurrentes obligatorios.
