import { useState } from "react";

const API = "http://127.0.0.1:8000";

const CHANGE_TYPES = [
  { value: "failure",         label: "Fitness Failure" },
  { value: "restore",         label: "Restore Fitness" },
  { value: "cleaning_missed", label: "Cleaning Missed" },
  { value: "cleaning_done",   label: "Cleaning Completed" },
  { value: "high_mileage",    label: "High Mileage (+5000 km)" },
  { value: "increase_risk",   label: "Increase Failure Risk (+30%)" },
  { value: "critical_job",    label: "Add Critical Job" },
  { value: "job_resolved",    label: "Resolve Critical Jobs" },
  { value: "brand_boost",     label: "Brand Boost (priority 5)" },
  { value: "brand_drop",      label: "Brand Drop (priority 1)" },
  { value: "high_usage",      label: "High Usage (+5000 km)" },
];

const DC = {
  SERVICE: { bg: "#d4edda", badge: "#28a745", text: "#fff" },
  STANDBY: { bg: "#fff3cd", badge: "#ffc107", text: "#333" },
  IBL:     { bg: "#f8d7da", badge: "#dc3545", text: "#fff" },
};

function DecisionBadge({ value }) {
  const c = DC[value] || { badge: "#aaa", text: "#fff" };
  return (
    <span style={{
      background: c.badge, color: c.text,
      padding: "2px 10px", borderRadius: 12, fontSize: 11, fontWeight: 700,
    }}>{value}</span>
  );
}

function ProbBar({ label, value, color }) {
  return (
    <div style={{ marginBottom: 4 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, marginBottom: 2 }}>
        <span style={{ color: "#555" }}>{label}</span>
        <span style={{ fontWeight: 700, color }}>{(value * 100).toFixed(0)}%</span>
      </div>
      <div style={{ background: "#e9ecef", borderRadius: 4, height: 6 }}>
        <div style={{ width: `${value * 100}%`, background: color, borderRadius: 4, height: 6, transition: "width 0.4s" }} />
      </div>
    </div>
  );
}

function SmartMessage({ row }) {
  if (row.changed) {
    if (row.new_decision === "IBL")
      return <div style={{ color: "#dc3545", fontSize: 11, fontWeight: 700, marginTop: 4 }}>
        High risk — moved to IBL
      </div>;
    if (row.new_decision === "SERVICE")
      return <div style={{ color: "#28a745", fontSize: 11, fontWeight: 700, marginTop: 4 }}>
        Recovered — promoted to SERVICE
      </div>;
    return <div style={{ color: "#856404", fontSize: 11, fontWeight: 700, marginTop: 4 }}>
      Decision changed
    </div>;
  }
  if (row.sim_prob < 0.3)
    return <div style={{ color: "#dc3545", fontSize: 11, marginTop: 4 }}>
      High risk — not recommended for service
    </div>;
  if (row.prob_delta < -0.2)
    return <div style={{ color: "#fd7e14", fontSize: 11, marginTop: 4 }}>
      AI confidence dropped significantly
    </div>;
  return null;
}

function ResultCard({ row }) {
  const dc = DC[row.new_decision] || DC.STANDBY;
  return (
    <div style={{
      background: row.changed ? dc.bg : "#f8f9fa",
      border: `1.5px solid ${row.changed ? dc.badge : "#dee2e6"}`,
      borderRadius: 10, padding: "14px 16px",
      boxShadow: row.changed ? "0 2px 8px rgba(0,0,0,0.12)" : "none",
      position: "relative",
    }}>
      {row.changed && (
        <div style={{
          position: "absolute", top: -8, right: 10,
          background: "#dc3545", color: "#fff",
          fontSize: 10, fontWeight: 700, padding: "2px 8px", borderRadius: 8,
        }}>CHANGED</div>
      )}

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
        <span style={{ fontWeight: 700, fontSize: 14 }}>🚆 {row.train_code}</span>
        <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
          {row.changed && (
            <>
              <DecisionBadge value={row.base_decision} />
              <span style={{ fontSize: 11, color: "#888" }}>→</span>
            </>
          )}
          <DecisionBadge value={row.new_decision} />
        </div>
      </div>

      <ProbBar
        label="AI Confidence (before)"
        value={row.base_prob}
        color="#6c757d"
      />
      <ProbBar
        label="AI Confidence (after)"
        value={row.sim_prob}
        color={row.sim_prob > 0.7 ? "#28a745" : row.sim_prob > 0.4 ? "#ffc107" : "#dc3545"}
      />

      {row.prob_delta !== 0 && (
        <div style={{
          fontSize: 11, marginTop: 6, fontWeight: 600,
          color: row.prob_delta > 0 ? "#28a745" : "#dc3545",
        }}>
          {row.prob_delta > 0 ? "+" : ""}{(row.prob_delta * 100).toFixed(0)}% AI confidence change
        </div>
      )}

      <SmartMessage row={row} />
    </div>
  );
}

export default function WhatIfPanel({ trainCodes }) {
  const [changes,  setChanges]  = useState([{ train_id: "", type: "failure" }]);
  const [results,  setResults]  = useState([]);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState(null);
  const [mode,     setMode]     = useState("ai");   // "ai" | "rule"
  const [view,     setView]     = useState("cards"); // "cards" | "table"

  const updateChange = (idx, field, val) =>
    setChanges(prev => prev.map((c, i) =>
      i === idx ? { ...c, [field]: field === "train_id" ? Number(val) : val } : c
    ));

  const addRow    = () => setChanges(p => [...p, { train_id: "", type: "failure" }]);
  const removeRow = (idx) => setChanges(p => p.filter((_, i) => i !== idx));
  const reset     = () => { setChanges([{ train_id: "", type: "failure" }]); setResults([]); };

  const run = async () => {
    const valid = changes.filter(c => c.train_id !== "" && c.train_id !== 0);
    if (!valid.length) return;
    setLoading(true); setError(null);
    try {
      const endpoint = mode === "ai" ? "/ai-simulate" : "/simulate";
      const res = await fetch(`${API}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ changes: valid }),
      });
      if (!res.ok) throw new Error(`API error ${res.status}`);
      setResults(await res.json());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const changed   = results.filter(r => r.changed);
  const isAI      = mode === "ai";

  // Normalise field names between AI and rule-based responses
  const normalise = (r) => ({
    ...r,
    base_prob:     r.base_prob     ?? (r.base_score  != null ? r.base_score  / 200 + 0.5 : 0.5),
    sim_prob:      r.sim_prob      ?? (r.new_score   != null ? r.new_score   / 200 + 0.5 : 0.5),
    prob_delta:    r.prob_delta    ?? (r.score_delta != null ? r.score_delta / 200 : 0),
    base_decision: r.base_decision,
    new_decision:  r.new_decision,
  });

  const TAB = (active) => ({
    padding: "5px 14px", borderRadius: 14, border: "none",
    cursor: "pointer", fontSize: 12, fontWeight: 600,
    background: active ? "#1a1a2e" : "#e9ecef",
    color:      active ? "#fff"    : "#555",
  });

  return (
    <div style={{ background: "#fff", borderRadius: 8, padding: 24,
                  boxShadow: "0 2px 8px rgba(0,0,0,0.08)", marginBottom: 28 }}>

      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 16 }}>
        <div>
          <h3 style={{ margin: "0 0 4px", fontSize: 15 }}>What-If Simulation</h3>
          <p style={{ margin: 0, fontSize: 12, color: "#666" }}>
            Apply scenario changes and see the impact on AI decisions in real-time.
          </p>
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <button style={TAB(mode === "ai")}   onClick={() => setMode("ai")}>AI Model</button>
          <button style={TAB(mode === "rule")} onClick={() => setMode("rule")}>Rule-Based</button>
        </div>
      </div>

      {/* Change builder */}
      <div style={{ marginBottom: 14 }}>
        {changes.map((c, idx) => (
          <div key={idx} style={{ display: "flex", gap: 8, marginBottom: 8, alignItems: "center" }}>
            <select value={c.train_id} onChange={e => updateChange(idx, "train_id", e.target.value)}
              style={{ padding: "7px 10px", borderRadius: 6, border: "1px solid #ccc", fontSize: 13, minWidth: 110 }}>
              <option value="">Select rake</option>
              {trainCodes.map(t => (
                <option key={t.train_id} value={t.train_id}>{t.train_code}</option>
              ))}
            </select>
            <select value={c.type} onChange={e => updateChange(idx, "type", e.target.value)}
              style={{ padding: "7px 10px", borderRadius: 6, border: "1px solid #ccc", fontSize: 13, flex: 1 }}>
              {CHANGE_TYPES.map(ct => (
                <option key={ct.value} value={ct.value}>{ct.label}</option>
              ))}
            </select>
            {changes.length > 1 && (
              <button onClick={() => removeRow(idx)}
                style={{ background: "#f8d7da", border: "none", borderRadius: 6,
                         padding: "7px 12px", cursor: "pointer", color: "#721c24", fontWeight: 700 }}>
                x
              </button>
            )}
          </div>
        ))}
      </div>

      {/* Action buttons */}
      <div style={{ display: "flex", gap: 8, marginBottom: 20, flexWrap: "wrap" }}>
        <button onClick={addRow}
          style={{ padding: "8px 16px", borderRadius: 6, border: "1px dashed #aaa",
                   background: "#f8f9fa", cursor: "pointer", fontSize: 13 }}>
          + Add change
        </button>
        <button onClick={run} disabled={loading}
          style={{ padding: "8px 22px", borderRadius: 6, border: "none",
                   background: loading ? "#aaa" : "#1a1a2e", color: "#fff",
                   cursor: loading ? "default" : "pointer", fontWeight: 700, fontSize: 13 }}>
          {loading ? "Running..." : `Run ${isAI ? "AI" : "Rule"} Simulation`}
        </button>
        {results.length > 0 && (
          <>
            <button onClick={reset}
              style={{ padding: "8px 16px", borderRadius: 6, border: "1px solid #ccc",
                       background: "#fff", cursor: "pointer", fontSize: 13 }}>
              Reset
            </button>
            <div style={{ marginLeft: "auto", display: "flex", gap: 6 }}>
              <button style={TAB(view === "cards")} onClick={() => setView("cards")}>Cards</button>
              <button style={TAB(view === "table")} onClick={() => setView("table")}>Table</button>
            </div>
          </>
        )}
      </div>

      {error && (
        <div style={{ background: "#f8d7da", borderRadius: 6, padding: 12,
                      color: "#721c24", fontSize: 13, marginBottom: 16 }}>{error}</div>
      )}

      {/* Results */}
      {results.length > 0 && (
        <>
          {/* Impact summary */}
          <div style={{ display: "flex", gap: 12, marginBottom: 20, flexWrap: "wrap" }}>
            {[
              { label: "Decisions changed", value: changed.length,
                color: changed.length > 0 ? "#dc3545" : "#28a745" },
              { label: "Now SERVICE",
                value: results.filter(r => r.new_decision === "SERVICE").length,
                color: "#28a745" },
              { label: "Now IBL",
                value: results.filter(r => r.new_decision === "IBL").length,
                color: "#dc3545" },
            ].map(s => (
              <div key={s.label} style={{
                background: "#f8f9fa", borderRadius: 8, padding: "10px 18px",
                borderLeft: `4px solid ${s.color}`,
              }}>
                <span style={{ fontWeight: 700, fontSize: 22, color: s.color }}>{s.value}</span>
                <span style={{ marginLeft: 8, fontSize: 13, color: "#555" }}>{s.label}</span>
              </div>
            ))}
          </div>

          {/* Changed rakes highlight strip */}
          {changed.length > 0 && (
            <div style={{ background: "#fff3cd", borderRadius: 8, padding: "12px 16px",
                          marginBottom: 20, border: "1px solid #ffc107" }}>
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8 }}>
                Changed decisions:
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {changed.map(r => (
                  <div key={r.train_id} style={{
                    background: "#fff", borderRadius: 8, padding: "6px 12px",
                    border: "1px solid #dee2e6", fontSize: 12,
                    display: "flex", alignItems: "center", gap: 6,
                  }}>
                    <strong>{r.train_code}</strong>
                    <DecisionBadge value={r.base_decision} />
                    <span style={{ color: "#888" }}>→</span>
                    <DecisionBadge value={r.new_decision} />
                    {isAI && (
                      <span style={{
                        fontSize: 11, fontWeight: 600,
                        color: r.prob_delta > 0 ? "#28a745" : "#dc3545",
                      }}>
                        ({r.prob_delta > 0 ? "+" : ""}{(r.prob_delta * 100).toFixed(0)}%)
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Card view */}
          {view === "cards" && (
            <div style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))",
              gap: 12,
            }}>
              {results.map((r, i) => <ResultCard key={i} row={normalise(r)} />)}
            </div>
          )}

          {/* Table view */}
          {view === "table" && (
            <div style={{ overflowX: "auto", borderRadius: 6, boxShadow: "0 1px 4px rgba(0,0,0,0.08)" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                <thead>
                  <tr style={{ background: "#1a1a2e", color: "#fff" }}>
                    {["Rake", "Depot",
                      isAI ? "Base Prob" : "Base Score",
                      isAI ? "Sim Prob"  : "Sim Score",
                      "Delta", "Before", "After", "Changed"].map(h => (
                      <th key={h} style={{ padding: "9px 12px", textAlign: "left", whiteSpace: "nowrap" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {results.map((r, i) => {
                    const n = normalise(r);
                    return (
                      <tr key={i} style={{
                        background: n.changed ? (DC[n.new_decision]?.bg || "#fff") : (i % 2 === 0 ? "#fafafa" : "#fff"),
                        borderBottom: "1px solid #eee",
                      }}>
                        <td style={{ padding: "8px 12px", fontWeight: 600 }}>{n.train_code}</td>
                        <td style={{ padding: "8px 12px" }}>{n.depot || "—"}</td>
                        <td style={{ padding: "8px 12px" }}>
                          {isAI ? `${(n.base_prob * 100).toFixed(0)}%` : r.base_score}
                        </td>
                        <td style={{ padding: "8px 12px" }}>
                          {isAI ? `${(n.sim_prob * 100).toFixed(0)}%` : r.new_score}
                        </td>
                        <td style={{ padding: "8px 12px", fontWeight: 600,
                                     color: n.prob_delta > 0 ? "#28a745" : n.prob_delta < 0 ? "#dc3545" : "#888" }}>
                          {n.prob_delta > 0 ? "+" : ""}{isAI ? `${(n.prob_delta * 100).toFixed(0)}%` : r.score_delta}
                        </td>
                        <td style={{ padding: "8px 12px" }}><DecisionBadge value={n.base_decision} /></td>
                        <td style={{ padding: "8px 12px" }}><DecisionBadge value={n.new_decision} /></td>
                        <td style={{ padding: "8px 12px", textAlign: "center" }}>
                          {n.changed
                            ? <span style={{ color: "#dc3545", fontWeight: 700 }}>YES</span>
                            : <span style={{ color: "#28a745" }}>—</span>}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}
