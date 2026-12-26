from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .event_store import EventStore
from .orchestrator import RemediationRequest, execute_council_pipeline
from .scenarios import SCENARIOS

app = FastAPI(
    title="AegisOps — Fault-Tolerant Multi-Agent Remediation Council",
    description="Zyrelyx Global AI Hackathon submission: 5-agent DAG with live chaos fault recovery, AST verification, SQLite checkpointing, and cryptographic audit trails.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = EventStore()


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "service": "aegisops-council", "scenarios": len(SCENARIOS)}


@app.get("/api/scenarios")
async def list_scenarios() -> dict[str, Any]:
    return {
        "scenarios": [
            {
                "id": s.id,
                "title": s.title,
                "severity": s.severity,
                "service": s.service,
                "alert_summary": s.alert_summary,
                "buggy_code": s.buggy_code,
                "repro_test": s.repro_test,
            }
            for s in SCENARIOS.values()
        ]
    }


@app.post("/api/council/run")
async def run_council(req: RemediationRequest) -> dict[str, Any]:
    return await execute_council_pipeline(req, store)


@app.get("/api/runs")
async def list_runs() -> dict[str, Any]:
    return {"runs": store.list_runs(limit=25)}


@app.get("/api/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, Any]:
    rec = store.get_run(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Run not found")
    return rec


_FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=_FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str) -> FileResponse:
        candidate = _FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
