from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class EventStore:
    """SQLite event-sourced checkpoint and cryptographic audit store for multi-agent runs."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path or Path(__file__).resolve().parents[1] / "aegisops_events.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    scenario_id TEXT,
                    title TEXT,
                    status TEXT,
                    chaos_mode TEXT,
                    llm_provider TEXT,
                    trace_sha256 TEXT,
                    created_at TEXT,
                    duration_ms REAL,
                    summary_json TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    agent TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    ts_utc TEXT NOT NULL
                )
                """
            )

    def save_run(
        self,
        run_id: str,
        scenario_id: str,
        title: str,
        status: str,
        chaos_mode: str,
        llm_provider: str,
        trace_sha256: str,
        created_at: str,
        duration_ms: float,
        summary: dict[str, Any],
        events: list[dict[str, Any]],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO runs
                (run_id, scenario_id, title, status, chaos_mode, llm_provider, trace_sha256, created_at, duration_ms, summary_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    scenario_id,
                    title,
                    status,
                    chaos_mode,
                    llm_provider,
                    trace_sha256,
                    created_at,
                    duration_ms,
                    json.dumps(summary),
                ),
            )
            conn.execute("DELETE FROM events WHERE run_id = ?", (run_id,))
            for seq, ev in enumerate(events):
                conn.execute(
                    """
                    INSERT INTO events (run_id, seq, agent, event_type, status, payload_json, ts_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        run_id,
                        seq,
                        ev.get("agent", "system"),
                        ev.get("event_type", "step"),
                        ev.get("status", "ok"),
                        json.dumps(ev.get("payload", {})),
                        ev.get("ts_utc", created_at),
                    ),
                )

    def list_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT run_id, scenario_id, title, status, chaos_mode, llm_provider, trace_sha256, created_at, duration_ms "
                "FROM runs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            if not row:
                return None
            ev_rows = conn.execute(
                "SELECT seq, agent, event_type, status, payload_json, ts_utc FROM events WHERE run_id = ? ORDER BY seq ASC",
                (run_id,),
            ).fetchall()
            out = dict(row)
            out["summary"] = json.loads(out.pop("summary_json") or "{}")
            out["events"] = [
                {
                    "seq": e["seq"],
                    "agent": e["agent"],
                    "event_type": e["event_type"],
                    "status": e["status"],
                    "payload": json.loads(e["payload_json"] or "{}"),
                    "ts_utc": e["ts_utc"],
                }
                for e in ev_rows
            ]
            return out
