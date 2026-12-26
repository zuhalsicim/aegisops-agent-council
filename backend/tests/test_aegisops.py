from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.scenarios import SCENARIOS

client = TestClient(app)


def test_health_and_scenarios() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["scenarios"] == 4

    s = client.get("/api/scenarios")
    assert s.status_code == 200
    assert len(s.json()["scenarios"]) == 4


def test_all_four_scenarios_reproduce_bug_and_verify_remediation() -> None:
    for sid in SCENARIOS:
        r = client.post("/api/council/run", json={"scenario_id": sid, "chaos_mode": "none"})
        assert r.status_code == 200
        d = r.json()
        assert d["repro_before"]["passed"] is False, f"{sid} baseline should fail"
        assert d["repro_after"]["passed"] is True, f"{sid} patched repro failed: {d['repro_after']}"
        assert d["adversarial_after"]["passed"] is True, f"{sid} adversarial failed: {d['adversarial_after']}"
        assert d["status"] == "VERIFIED_REMEDIATED"
        assert len(d["trace_sha256"]) == 64


def test_chaos_hallucinated_patch_trips_breaker_rolls_back_and_recovers() -> None:
    r = client.post(
        "/api/council/run",
        json={"scenario_id": "sqli-auth-bypass", "chaos_mode": "hallucinated_patch", "max_retries": 3},
    )
    assert r.status_code == 200
    d = r.json()
    assert d["status"] == "VERIFIED_REMEDIATED"
    assert d["circuit_breaker"]["trips"] == 1
    assert d["circuit_breaker"]["rollbacks"] == 1
    assert d["circuit_breaker"]["state"] == "CLOSED"
    event_types = [e["event_type"] for e in d["events"]]
    assert "patch_rejected_circuit_tripped" in event_types
    assert "checkpoint_rollback" in event_types
    assert "sandbox_and_fuzz_verified" in event_types

    # Verify SQLite event-sourced audit retrieval
    stored = client.get(f"/api/runs/{d['run_id']}")
    assert stored.status_code == 200
    assert stored.json()["trace_sha256"] == d["trace_sha256"]
    assert len(stored.json()["events"]) == len(d["events"])


def test_chaos_timeout_and_adversarial_regression_recovery() -> None:
    for mode in ("agent_timeout", "adversarial_regression"):
        r = client.post("/api/council/run", json={"scenario_id": "financial-rounding-race", "chaos_mode": mode})
        assert r.status_code == 200
        d = r.json()
        assert d["status"] == "VERIFIED_REMEDIATED"
        assert d["circuit_breaker"]["trips"] >= 1
