# 🛡️ AegisOps — Fault-Tolerant Multi-Agent Incident & Code Remediation Council

> **Zyrelyx Global AI Hackathon Submission (Target: $3,000 Frontier Innovation Award)**  
> **Live Production Demo**: https://aegisops-zyrelyx.sicimzuhal.workers.dev  
> A production-grade, 5-agent autonomous code remediation DAG featuring **real Python AST security analysis**, **isolated subprocess test & adversarial fuzz verification**, **live interactive chaos fault injection**, **circuit-breaker checkpoint rollback (SQLite event sourcing)**, and **SHA-256 cryptographic audit digests**.

![AegisOps Live Dashboard](docs/screenshot.png)

---

## Why AegisOps Wins on Zyrelyx's Exact Judging Rubric

1. **System Architecture & Code Quality**: Modular 5-agent DAG (`TriageAgent → DiagnosticianAgent → PatchAgent → AdversarialVerifierAgent → ConsensusController`) backed by SQLite event sourcing (`event_store.py`) and zero mockups.
2. **Orchestration & Reliability**: Every patch must survive **both** reproduction tests AND an **Adversarial Red-Team Fuzz Suite** inside an isolated `-I` Python subprocess sandbox (`sandbox.py`) before Quorum Consensus seals the diff.
3. **Fault Tolerance & Resilience (Live Interactive Chaos Testing!)**: Judges can inject 3 real failure modes right in the UI (`hallucinated_patch`, `agent_timeout`, `adversarial_regression`) and watch the Adversarial Verifier reject the unsafe patch, trip the **Circuit Breaker (`CLOSED → OPEN → HALF_OPEN → CLOSED`)**, roll back to the SQLite checkpoint, failover cleanly, and converge to verified passing code.
4. **Real-World Practicality**: Ships with 4 real P0/P1 production incidents (*SQLi + Timing Attack*, *Float Ledger Drift + Negative Transfer Exploit*, *Sliding-Window OOM Leak*, *Circuit Breaker Permanent Lockout*), supports optional **BYOK OpenAI-compatible LLMs** with deterministic verified fallback, and deploys in 1 click via `Dockerfile` + `render.yaml`.

---

## Quickstart & 1-Click Deployment

```bash
cd backend
pip install -r requirements.txt
pytest -v
python -m uvicorn app.main:app --host 127.0.0.1 --port 8766
```
Open **`http://127.0.0.1:8766`**.

### Free Live Public Deployment (Required by Zyrelyx before Dec 31!)
Push to GitHub → Connect to [Render.com](https://render.com) → **New Blueprint** (auto-reads `render.yaml` & `Dockerfile`) → live public URL in ~2 minutes!
