# Asistente de IA Conversacional — GlobalValue v3.1 (Regla Permanente 4)

## Capacidades y Modos
Accesible desde cualquier pantalla mediante el botón de IA en la barra superior o el atajo **`Ctrl + I` / `Cmd + I`**.

- **10 modos especializados + detección automática (`auto`)**: `cartera`, `activo`, `watchlist`, `comparador`, `screener`, `sugerencias`, `tesis`, `desviaciones`, `libre`, `explicacion`.
- **Contexto en tiempo real**: inyecta automáticamente composición y desviaciones de tu cartera, el activo actualmente abierto (cotización en vivo, estimación de 4 precios, scoring), tu watchlist y el riesgo geopolítico.
- **Streaming SSE**: `POST /api/v1/ai/chat/stream` y respuesta estructurada en `POST /api/v1/ai/chat`.

## Proveedores compatibles (API key exclusivamente en el BFF / GitHub Secrets)
Configura cualquiera de estas variables de entorno en el BFF (nunca en el frontend):
- `DEEPSEEK_API_KEY` (`deepseek-chat`)
- `OPENAI_API_KEY` (`gpt-4o-mini`)
- `GROQ_API_KEY` (`llama-3.3-70b-versatile`)
- `MISTRAL_API_KEY` (`mistral-small-latest`)
- Opcional: `AI_BASE_URL` y `AI_MODEL` para personalizar proveedor/modelo.
- **Fallback cuantitativo local**: si no hay clave externa o el proveedor falla, responde el motor cuantitativo local con cifras reales de tu cartera y del catálogo sin bloquear la app.

## Seguridad, Privacidad y RGPD
- Limpieza automática (`scrub_sensitive_data`) de emails, IBANs y tokens antes de cualquier llamada externa.
- Compactación automática de conversaciones largas (`>8` turnos).
- Consentimiento explícito requerido (`consent_accepted`).
- Exportación (`GET /api/v1/ai/conversations`) y borrado definitivo (`DELETE /api/v1/ai/conversations`).
- Pie legal discreto y no intrusivo: *«Esta respuesta es informativa y no constituye asesoramiento financiero. El asistente puede cometer errores; verifica siempre los datos antes de tomar decisiones.»*
