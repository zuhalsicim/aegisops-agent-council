# 🚨 URGENT SUBMISSION GUIDE — Zyrelyx Global AI Hackathon (Deadline: Dec 31, 2026 @ 7:15 AM PST / 16:15 CET!)

**Prize Target**: **$3,000 Cash (*Frontier Innovation Award*)** + up to $3,000 AI infra credits  
**Devpost URL**: https://zyrelyx-global-ai-hackathon.devpost.com/  
**Winners Announced**: **January 9, 2027** (Fastest cash turnaround of all 4 targets!)

---

## 15-Minute Launch & Submit Checklist (Do Before Dec 31!)

1. **Push to GitHub (Public Repo)**:
   ```powershell
   cd "c:\Users\7600X PC\Downloads\TheUltimateGamingSetup\02-zyrelyx-agent-foundry"
   git init; git add .; git commit -m "feat: AegisOps fault-tolerant multi-agent remediation council"
   gh repo create aegisops-agent-council --public --source=. --push
   ```
2. **Deploy Live URL (CRITICAL — Zyrelyx disqualifies local-only/mockups!)**:
   - Go to https://dashboard.render.com → **New + → Blueprint** → pick `aegisops-agent-council` → click **Apply** (`render.yaml` + `Dockerfile` builds React + FastAPI automatically on Render Free tier!).
   - Verify `https://<your-app>.onrender.com/api/health` returns `{"status":"ok","scenarios":4}`.
3. **Record a 2.5-Minute Demo Video (YouTube Unlisted/Public)**:
   - **0:00–0:25**: Open your live Render URL. Explain the 5-agent DAG and that every test executes inside a real isolated Python subprocess sandbox — zero mockups.
   - **0:25–1:15 (THE KILLER DEMO)**: Select `P0 · SQL Injection & Timing Auth Bypass` + Chaos Mode = **`Inject Hallucinated Bad Patch`**. Click **Launch Autonomous Remediation Council**. Show the amber `Fault Caught & Recovered` badges, `Breaker Trips: 1`, `Rollbacks: 1`, `State: CLOSED`, the failed baseline SQLi reproduction vs passing adversarial fuzz test, and the color-coded unified diff!
   - **1:15–1:55**: Switch to `P0 · Ledger Float Precision Drift` + Chaos Mode = **`Inject Upstream LLM Timeout`**. Run it, click **Export Postmortem (.md)**, and click a previous run in the **SQLite Audit History** sidebar to prove full event-sourced persistence & SHA-256 verification.
   - **1:55–2:25**: Briefly show `pytest -v` passing all 4 production scenarios + chaos recovery tests cleanly.
4. **Paste into Devpost Submission**:
   - **Project Name**: `AegisOps — Fault-Tolerant Multi-Agent Incident & Code Remediation Council`
   - **Tagline**: `5-agent autonomous code remediation DAG with live chaos fault injection, real Python AST/sandbox verification, circuit-breaker checkpoint rollback, and SHA-256 audit traces.`
   - **Try it out link**: Your live Render URL!
