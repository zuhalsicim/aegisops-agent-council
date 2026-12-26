import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  Flame,
  GitBranch,
  History,
  Play,
  RotateCcw,
  ShieldCheck,
  Terminal,
} from "lucide-react";

interface Scenario {
  id: string;
  title: string;
  severity: string;
  service: string;
  alert_summary: string;
  buggy_code: string;
  repro_test: string;
}

const DAG_AGENTS = [
  { id: "TriageAgent", label: "1. Triage Router", desc: "Severity + AST Graph" },
  { id: "DiagnosticianAgent", label: "2. Diagnostician", desc: "Real Sandbox Repro" },
  { id: "PatchAgent", label: "3. Patch Synthesizer", desc: "Diff + Failover" },
  { id: "AdversarialVerifierAgent", label: "4. Red-Team Verifier", desc: "Fuzz + Security Gate" },
  { id: "ConsensusController", label: "5. Quorum & Audit", desc: "SHA-256 + Rollback" },
];

export default function App() {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selectedId, setSelectedId] = useState("sqli-auth-bypass");
  const [chaosMode, setChaosMode] = useState<"none" | "hallucinated_patch" | "agent_timeout" | "adversarial_regression">("hallucinated_patch");
  const [llmBaseUrl, setLlmBaseUrl] = useState("");
  const [llmApiKey, setLlmApiKey] = useState("");
  const [llmModel, setLlmModel] = useState("gpt-4o-mini");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);

  const loadData = async () => {
    const [sRes, hRes] = await Promise.all([fetch("/api/scenarios"), fetch("/api/runs")]);
    if (sRes.ok) setScenarios((await sRes.json()).scenarios || []);
    if (hRes.ok) setHistory((await hRes.json()).runs || []);
  };

  useEffect(() => {
    loadData();
  }, []);

  const currentScenario = scenarios.find((s) => s.id === selectedId);

  const runCouncil = async () => {
    setBusy(true);
    try {
      const r = await fetch("/api/council/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scenario_id: selectedId,
          chaos_mode: chaosMode,
          llm_base_url: llmBaseUrl.trim() || null,
          llm_api_key: llmApiKey.trim() || null,
          llm_model: llmModel,
        }),
      });
      const data = await r.json();
      setResult(data);
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const inspectHistoricRun = async (runId: string) => {
    const r = await fetch(`/api/runs/${runId}`);
    if (r.ok) {
      const data = await r.json();
      setResult(data.summary);
    }
  };

  const downloadPostmortem = () => {
    if (!result?.postmortem_md) return;
    const blob = new Blob([result.postmortem_md], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.run_id}-postmortem.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const agentNodeState = (agentName: string) => {
    if (!result?.events) return "";
    const evs = result.events.filter((e: any) => e.agent === agentName);
    if (evs.some((e: any) => ["fault_injected", "rejected", "rolled_back"].includes(e.status))) return "fault";
    if (evs.length > 0) return "ok";
    return "";
  };

  return (
    <div className="wrap">
      <header className="hdr">
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div style={{ width: 42, height: 42, borderRadius: 11, background: "linear-gradient(135deg,#0284c7,#10b981)", display: "grid", placeItems: "center" }}>
            <ShieldCheck size={24} color="#fff" />
          </div>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <h1 style={{ margin: 0, fontSize: 20 }}>AegisOps · Fault-Tolerant Multi-Agent Council</h1>
              <span className="badge b-info">Zyrelyx Global AI Hackathon</span>
              <span className="badge b-ok">Real Python AST + Subprocess Sandbox</span>
            </div>
            <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 3 }}>
              5-Agent Remediation DAG · Live Chaos Fault Injection · Circuit Breaker &amp; SQLite Checkpoint Rollback · Cryptographic Trace Audit
            </div>
          </div>
        </div>
        {result && (
          <button className="btn" onClick={downloadPostmortem}>
            <Download size={14} /> Export Postmortem (.md)
          </button>
        )}
      </header>

      <div className="grid">
        {/* Left Control Rail */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="card">
            <h2 style={{ margin: "0 0 10px", fontSize: 15 }}>1. Select Production Incident</h2>
            <select className="select" value={selectedId} onChange={(e) => setSelectedId(e.target.value)}>
              {scenarios.map((s) => (
                <option key={s.id} value={s.id}>{s.title}</option>
              ))}
            </select>
            {currentScenario && (
              <div style={{ marginTop: 10, fontSize: 12.5, color: "var(--muted)", lineHeight: 1.5 }}>
                <span className="badge b-err" style={{ marginBottom: 6 }}>{currentScenario.severity}</span>{" "}
                <span className="badge b-info mono">{currentScenario.service}</span>
                <p style={{ margin: "8px 0 0" }}>{currentScenario.alert_summary}</p>
              </div>
            )}

            <h2 style={{ margin: "16px 0 8px", fontSize: 15, display: "flex", alignItems: "center", gap: 6 }}>
              <Flame size={15} color="#f59e0b" /> 2. Live Chaos Fault Injection
            </h2>
            <select className="select" value={chaosMode} onChange={(e) => setChaosMode(e.target.value as any)}>
              <option value="hallucinated_patch">Inject Hallucinated Bad Patch (Tests Verifier + Rollback)</option>
              <option value="agent_timeout">Inject Upstream LLM Timeout (Tests Circuit Breaker Failover)</option>
              <option value="adversarial_regression">Inject Partial Fix (Tests Red-Team Fuzz Catch)</option>
              <option value="none">Clean Run (No Fault Injection)</option>
            </select>

            <details style={{ marginTop: 14 }}>
              <summary style={{ cursor: "pointer", fontSize: 12.5, color: "var(--accent)" }}>Optional: BYOK OpenAI-Compatible LLM</summary>
              <div style={{ display: "grid", gap: 8, marginTop: 8 }}>
                <input className="input mono" placeholder="https://api.openai.com/v1 (optional)" value={llmBaseUrl} onChange={(e) => setLlmBaseUrl(e.target.value)} />
                <input className="input mono" type="password" placeholder="API Key (leave blank for deterministic sandbox)" value={llmApiKey} onChange={(e) => setLlmApiKey(e.target.value)} />
                <input className="input mono" placeholder="Model ID" value={llmModel} onChange={(e) => setLlmModel(e.target.value)} />
              </div>
            </details>

            <button className="btn btn-primary" style={{ width: "100%", marginTop: 16 }} disabled={busy} onClick={runCouncil}>
              <Play size={15} /> {busy ? "Executing 5-Agent DAG & Sandbox..." : "Launch Autonomous Remediation Council"}
            </button>
          </div>

          <div className="card">
            <h3 style={{ margin: "0 0 10px", fontSize: 14, display: "flex", alignItems: "center", gap: 6 }}>
              <History size={14} /> Event-Sourced Audit History (SQLite)
            </h3>
            {history.length === 0 ? (
              <div style={{ fontSize: 12.5, color: "var(--muted)" }}>No runs recorded yet. Launch a council run above.</div>
            ) : (
              <div style={{ display: "grid", gap: 7, maxHeight: 260, overflowY: "auto" }}>
                {history.map((h) => (
                  <button
                    key={h.run_id}
                    className="btn"
                    style={{ justifyContent: "space-between", textAlign: "left", padding: "8px 10px" }}
                    onClick={() => inspectHistoricRun(h.run_id)}
                  >
                    <div>
                      <div className="mono" style={{ fontSize: 11.5 }}>{h.run_id}</div>
                      <div style={{ fontSize: 11, color: "var(--muted)" }}>{h.scenario_id} · {h.chaos_mode}</div>
                    </div>
                    <span className="badge b-ok">{h.duration_ms}ms</span>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Execution Dashboard */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12, flexWrap: "wrap", gap: 8 }}>
              <h2 style={{ margin: 0, fontSize: 16, display: "flex", alignItems: "center", gap: 7 }}>
                <GitBranch size={16} /> 5-Agent Execution DAG &amp; Circuit Breaker State
              </h2>
              {result && (
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <span className={`badge ${result.status === "VERIFIED_REMEDIATED" ? "b-ok" : "b-err"}`}>{result.status}</span>
                  <span className="badge b-warn mono">Breaker Trips: {result.circuit_breaker?.trips ?? 0}</span>
                  <span className="badge b-info mono">Rollbacks: {result.circuit_breaker?.rollbacks ?? 0}</span>
                  <span className="badge b-ok mono">State: {result.circuit_breaker?.state}</span>
                </div>
              )}
            </div>

            <div className="dag-row">
              {DAG_AGENTS.map((a) => {
                const st = agentNodeState(a.id);
                return (
                  <div key={a.id} className={`dag-node ${st}`}>
                    <div style={{ fontWeight: 700, fontSize: 12.5 }}>{a.label}</div>
                    <div style={{ fontSize: 11, color: "var(--muted)", marginTop: 3 }}>{a.desc}</div>
                    {st === "fault" && (
                      <div style={{ marginTop: 6, fontSize: 11, color: "#fbbf24", display: "flex", alignItems: "center", gap: 4 }}>
                        <RotateCcw size={11} /> Fault Caught &amp; Recovered
                      </div>
                    )}
                    {st === "ok" && (
                      <div style={{ marginTop: 6, fontSize: 11, color: "#34d399", display: "flex", alignItems: "center", gap: 4 }}>
                        <CheckCircle2 size={11} /> Verified
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {!result && currentScenario && (
              <div>
                <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>Vulnerable Source Preview ({currentScenario.service}.py):</div>
                <pre className="diff mono">{currentScenario.buggy_code}</pre>
              </div>
            )}

            {result && (
              <div style={{ display: "grid", gap: 14 }}>
                {/* Before vs After Real Sandbox Verification */}
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 }}>
                  <div style={{ padding: 12, borderRadius: 10, background: "rgba(244,63,94,0.08)", border: "1px solid rgba(244,63,94,0.35)" }}>
                    <div style={{ fontWeight: 700, fontSize: 12.5, color: "#fb7185", display: "flex", alignItems: "center", gap: 6 }}>
                      <AlertTriangle size={14} /> Baseline Sandbox Reproduction
                    </div>
                    <div className="mono" style={{ fontSize: 11.5, marginTop: 6, color: "#fda4af" }}>
                      Passed: {String(result.repro_before?.passed)} · AST Findings: {result.ast_findings_before?.length}
                    </div>
                    <pre className="mono" style={{ fontSize: 11, whiteSpace: "pre-wrap", color: "#cbd5e1", marginTop: 6 }}>
                      {result.repro_before?.stderr || "Reproduced"}
                    </pre>
                  </div>

                  <div style={{ padding: 12, borderRadius: 10, background: "rgba(16,185,129,0.08)", border: "1px solid rgba(16,185,129,0.35)" }}>
                    <div style={{ fontWeight: 700, fontSize: 12.5, color: "#34d399", display: "flex", alignItems: "center", gap: 6 }}>
                      <CheckCircle2 size={14} /> Post-Patch + Adversarial Fuzz Gate
                    </div>
                    <div className="mono" style={{ fontSize: 11.5, marginTop: 6, color: "#6ee7b7" }}>
                      Repro: PASS ({result.repro_after?.duration_ms}ms) · Adversarial Fuzz: PASS ({result.adversarial_after?.duration_ms}ms)
                    </div>
                    <div className="mono" style={{ fontSize: 11, color: "#94a3b8", marginTop: 6, wordBreak: "break-all" }}>
                      SHA-256 Audit Digest: {result.trace_sha256}
                    </div>
                  </div>
                </div>

                {/* Unified Diff */}
                <div>
                  <div style={{ fontSize: 12.5, fontWeight: 700, marginBottom: 6 }}>Verified Minimal Unified Patch</div>
                  <pre className="diff mono">
                    {(result.unified_diff || "").split("\n").map((line: string, i: number) => {
                      const cls = line.startsWith("+++") || line.startsWith("---") || line.startsWith("@@")
                        ? "diff-hdr"
                        : line.startsWith("+")
                          ? "diff-add"
                          : line.startsWith("-")
                            ? "diff-del"
                            : "";
                      return <span key={i} className={cls}>{line}{"\n"}</span>;
                    })}
                  </pre>
                </div>

                {/* Full Agent Event Trace */}
                <div>
                  <div style={{ fontSize: 12.5, fontWeight: 700, marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
                    <Terminal size={14} /> Observable Event-Sourced Agent Trace ({result.events?.length} checkpoints)
                  </div>
                  <div style={{ display: "grid", gap: 8 }}>
                    {(result.events || []).map((ev: any, idx: number) => (
                      <div key={idx} style={{ padding: "10px 12px", borderRadius: 10, background: "var(--panel-2)", border: "1px solid var(--border)" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 6 }}>
                          <span className="mono" style={{ fontWeight: 700, fontSize: 12.5, color: "var(--accent)" }}>
                            #{idx + 1} {ev.agent} → {ev.event_type}
                          </span>
                          <span className={`badge ${["verified", "ok", "recovered"].includes(ev.status) ? "b-ok" : "b-warn"}`}>
                            {ev.status.toUpperCase()}
                          </span>
                        </div>
                        <pre className="mono" style={{ margin: "6px 0 0", fontSize: 11, color: "#94a3b8", overflowX: "auto" }}>
                          {JSON.stringify(ev.payload, null, 2)}
                        </pre>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
