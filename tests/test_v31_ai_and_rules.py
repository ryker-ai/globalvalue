"""GlobalValue v3.1 Tests: Conversational AI (Regla 4), 120-Asset Real-Time Load (Regla 2), Creative Pro Tools (Reglas 6-7)."""

from __future__ import annotations

import time
from fastapi.testclient import TestClient

from services.bff.app.ai_assistant import compact_history, detect_ai_mode, scrub_sensitive_data
from services.bff.app.main import app

client = TestClient(app)


def test_regla4_ai_modes_context_streaming_pii_compaction_and_gdpr() -> None:
    # 1. All modes listed + footer disclaimer
    modes = client.get("/api/v1/ai/modes")
    assert modes.status_code == 200
    assert len(modes.json()["modes"]) >= 10
    assert "no constituye asesoramiento financiero" in modes.json()["footer_disclaimer"].lower()

    # 2. Automatic mode detection
    assert detect_ai_mode("Analiza las desviaciones de mi cartera") == "desviaciones"
    assert detect_ai_mode("¿Qué opinas de mis posiciones?", viewed_symbol="MSFT") == "cartera"
    assert detect_ai_mode("¿Está barata?", viewed_symbol="MSFT") == "activo"
    assert detect_ai_mode("Explica qué es el WACC") == "explicacion"

    # 3. Real-time portfolio & viewed asset context answers without generic refusals
    r_asset = client.post(
        "/api/v1/ai/chat",
        json={"question": "¿A qué precio es buena compra MSFT?", "mode": "auto", "viewed_symbol": "MSFT", "consent_accepted": True},
    )
    assert r_asset.status_code == 200
    body = r_asset.json()
    assert body["mode"] == "activo"
    assert body["is_ai_response"] is True
    assert "MSFT" in body["answer"] and "Ideal" in body["answer"]
    assert len(body["follow_up_questions"]) >= 1

    r_port = client.post(
        "/api/v1/ai/chat",
        json={"question": "Revisa mi cartera y sus desviaciones", "mode": "cartera", "consent_accepted": True},
    )
    assert r_port.status_code == 200
    assert "posiciones" in r_port.json()["answer"].lower()

    # 4. Consent enforcement
    denied = client.post("/api/v1/ai/chat", json={"question": "Hola", "consent_accepted": False})
    assert denied.status_code == 403

    # 5. SSE Streaming
    stream_resp = client.post(
        "/api/v1/ai/chat/stream",
        json={"question": "Explica el margen de seguridad", "mode": "explicacion", "consent_accepted": True},
    )
    assert stream_resp.status_code == 200
    assert "data:" in stream_resp.text and "[DONE]" in stream_resp.text

    # 6. PII / secret scrubbing & history compaction
    scrubbed = scrub_sensitive_data("Mi email es test@example.com, token sk_secret1234567890 e IBAN ES9121000418450200051332")
    assert "test@example.com" not in scrubbed
    assert "sk_secret1234567890" not in scrubbed
    assert "ES9121000418450200051332" not in scrubbed

    long_hist = [{"role": "user", "content": f"msg {i}"} for i in range(15)]
    comp = compact_history(long_hist, max_turns=8)
    assert len(comp) == 9 and comp[0]["role"] == "system"

    # 7. GDPR export & erasure of AI conversations
    assert len(client.get("/api/v1/ai/conversations").json()["conversations"]) >= 1
    assert client.delete("/api/v1/ai/conversations").json()["erased"] is True


def test_regla2_120_simultaneous_realtime_assets_performance() -> None:
    many = ",".join([f"ASSET{i}" for i in range(120)])
    t0 = time.perf_counter()
    resp = client.get(f"/api/v1/quotes/batch?symbols={many}&tick_seq=7")
    elapsed = time.perf_counter() - t0
    assert resp.status_code == 200
    assert resp.json()["count"] == 120
    assert "no-store" in (resp.headers.get("Cache-Control") or "")
    assert elapsed < 1.5


def test_reglas6_7_fire_sensitivity_fx_and_similar_assets() -> None:
    fire = client.post(
        "/api/v1/simulators/fire",
        json={"current_net_worth": 60000, "annual_expenses": 30000, "monthly_savings": 1500},
    )
    assert fire.status_code == 200
    assert fire.json()["fire_target_number"] == 750000.0
    assert fire.json()["years_to_fire"] > 0

    sens = client.get("/api/v1/valuation/sensitivity/MSFT")
    assert sens.status_code == 200
    assert len(sens.json()["matrix_3x3"]) == 3
    assert sens.json()["scenarios"]["optimista"]["precio_ideal"] > sens.json()["scenarios"]["pesimista"]["precio_ideal"]

    fx = client.get("/api/v1/fx/convert?amount=1000&from_ccy=USD&to_ccy=EUR")
    assert fx.status_code == 200 and fx.json()["converted_amount"] > 0

    sim = client.get("/api/v1/assets/MSFT/similar?limit=4")
    assert sim.status_code == 200 and len(sim.json()["similar"]) == 4
