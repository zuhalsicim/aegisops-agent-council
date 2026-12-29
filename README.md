# 🛡️ AegisOps — Fault-Tolerant 5-Agent Code Remediation Council

[![CI](https://github.com/zuhalsicim/aegisops-agent-council/actions/workflows/ci.yml/badge.svg)](https://github.com/zuhalsicim/aegisops-agent-council/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

- **Live Production Edge App (`HTTP 200`):** https://aegisops-zyrelyx.sicimzuhal.workers.dev
- **Technical Walkthrough Video (2:20):** https://youtu.be/iZfW4t_VarI
- **Devpost Submission:** https://devpost.com/software/aegisops-fault-tolerant-5-agent-code-remediation-council

A production-grade, **5-agent autonomous code remediation DAG** built for the **Zyrelyx Global AI Hackathon**, featuring **real Python AST security analysis**, **isolated `-I` subprocess regression & adversarial red-team fuzz verification**, **live interactive chaos fault injection**, **circuit-breaker checkpoint rollback (SQLite event sourcing)**, and **SHA-256 cryptographic audit digests**.

![AegisOps Live Dashboard](docs/screenshot.png)

---

## Architecture & Fault-Tolerance Flow

```mermaid
flowchart LR
  A["1. TriageAgent"] --> B["2. DiagnosticianAgent"]
  B --> C["3. PatchAgent (BYOK LLM / Deterministic Fallback)"]
  C --> D["4. AdversarialVerifierAgent (AST + -I Subprocess Fuzz)"]
  D -- "Unsafe / Chaos Fault Caught" --> E["Circuit Breaker (CLOSED -> OPEN -> HALF_OPEN)"]
  E -- "SQLite Checkpoint Rollback" --> C
  D -- "All Regression & Red-Team Checks Pass" --> F["5. ConsensusController (SHA-256 Audit Seal + Postmortem)"]
```

| Module | Responsibility |
| :--- | :--- |
| [`backend/app/orchestrator.py`](backend/app/orchestrator.py) | 5-agent DAG scheduler, circuit-breaker state machine (`CLOSED -> OPEN -> HALF_OPEN -> CLOSED`), chaos fault injector, and failover rollback |
| [`backend/app/sandbox.py`](backend/app/sandbox.py) | Deterministic Python `ast` security scanner + isolated `python -I` subprocess test & adversarial fuzz runner |
| [`backend/app/event_store.py`](backend/app/event_store.py) | Immutable SQLite event-sourced run ledger, checkpoint persistence, and SHA-256 tamper-evident trace digests |
| [`backend/app/scenarios.py`](backend/app/scenarios.py) | 4 real P0/P1 production incidents (*SQLi + Timing Auth Bypass*, *Float Ledger Drift*, *Sliding-Window OOM Leak*, *Circuit Breaker Lockout*) |
| [`backend/app/main.py`](backend/app/main.py) | FastAPI REST API (`/api/health`, `/api/scenarios`, `/api/council/run`, `/api/runs`) + built SPA server |
| [`frontend/src/App.tsx`](frontend/src/App.tsx) | Interactive remediation console, live chaos fault selector, unified diff viewer, and Markdown postmortem exporter |

---

## 30-Second Judge Verification Guide

1. **Open the Live Edge Deployment:** Visit https://aegisops-zyrelyx.sicimzuhal.workers.dev (or run locally via Docker/FastAPI below).
2. **Trigger Real Chaos Fault Recovery:** Select **`P0 · SQL Injection & Timing Auth Bypass`** with Chaos Mode = **`Inject Hallucinated Bad Patch`** and click **Launch Autonomous Remediation Council**.
3. **Verify Every Safety Invariant:** Observe the Adversarial Verifier reject the unsafe patch, trip the Circuit Breaker (`trips: 1`), roll back to the checkpoint, converge to `VERIFIED_REMEDIATED`, render the color-coded unified diff, and seal the trace with a verifiable SHA-256 digest.
4. **Optional API Smoke Test:**
   ```bash
   curl -s https://aegisops-zyrelyx.sicimzuhal.workers.dev/api/health
   curl -s -X POST https://aegisops-zyrelyx.sicimzuhal.workers.dev/api/council/run \
     -H "Content-Type: application/json" \
     -d '{"scenario_id":"sqli-auth-bypass","chaos_mode":"hallucinated_patch"}'
   ```

---

## Local Verification & Self-Hosting (`4/4 pytest Passing`)

```bash
cd backend
pip install -r requirements.txt
python -m pytest -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8766
```

- Verified test suite (`backend/tests/test_aegisops.py`): **4/4 passing** (`test_health_and_scenarios`, `test_all_four_scenarios_reproduce_bug_and_verify_remediation`, `test_chaos_hallucinated_patch_trips_breaker_rolls_back_and_recovers`, `test_chaos_timeout_and_adversarial_regression_recovery`).
- Container & PaaS ready: ships with [`Dockerfile`](Dockerfile) and [`render.yaml`](render.yaml) for 1-click self-hosted FastAPI + React deployment, plus optional BYOK OpenAI-compatible LLM support with deterministic verified fallback.
