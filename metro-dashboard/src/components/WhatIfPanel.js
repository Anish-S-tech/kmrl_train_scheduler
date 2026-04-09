import { useState } from "react";

const API = "http://127.0.0.1:8000";

const CHANGE_TYPES = [
  { value: "failure",         label: "Fitness Failure" },
  { value: "restore",         label: "Restore Fitness" },
  { value: "cleaning_missed", label: "Cleaning Missed" },
  { value: "cleaning_done",   label: "Cleaning Completed" },
  { value: "high_mileage",    label: "High Mileage (+5000 km)" },
  { value: "critical_job",    label: "Add Critical Job" },
  { value: "job_resolved",    label: "Resolve Critical Jobs" },
  { value: "brand_boost",     label: "Brand Boost (priority 5)" },
  { value: "brand_drop",      label: "Brand Drop (priority 1)" },
];

const DECISION_COLOR = {
  SERVICE:     { bg: "#d4edda", badge: "#28a745", text: "#fff" },
  STANDBY:     { bg: "#fff3cd", badge: "#ffc107", text: "#333" },
  MAINTENANCE: { bg: "#f8d7da", badge: "#dc3545", text: "#fff" },
};

function Badge({ value }) {
  const c = DECISION_COLOR[value] || { badge: "#aaa", text: "#fff" };
  return (
    <span style={{
      background: c.badge, color: c.text,
      padding: "2px 10px", borderRadius: 12,
      fontSize: 11, fontWeight: 700,
    }}>{value}</span>
  );
}

function DeltaBadge({ delta }) {
  if (delta === 0) return <span style={{ color: "#888" }}>—</span>;
  const color = delta > 0 ? "#28a745" : "#dc3545";
  return <span style={{ color, fontWeight: 700 }}>{delta > 0 ? "+" : ""}{delta}</span>;
}

export default function WhatIfPanel({ trainCodes }) {
  const [changes,  setChanges]  = useState([{ train_id: "", type: "failure" }]);
  const [results,  setResults]  = useState([]);
  const [loading,  setLoading]  = useState(false);
  const [error,    setError]    = useState(null);
  const [showAll,  setShowAll]  = useState(false);

  const updateChange = (idx, field, value) => {
    setChanges(prev => prev.map((c, i) =>
      i === idx ? { ...c, [field]: field === "train_id" ? Number(value) : value } : c
    ));
  };

  const addRow    = () => setChanges(p => [...p, { train_id: "", type: "failure" }]);
  const removeRow = (idx) => setChanges(p => p.filter((_, i) => i !== idx));

  const runSimulation = async () => {
    const valid = changes.filter(c => c.train_id !== "" && c.train_id !== 0);
    if (!valid.length) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API}/simulate`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ changes: valid }),
      });
      if (!res.ok) throw new Error(`API error ${res.status}`);
      setResults(await res.json());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const reset = () => { setChanges([{ train_id: "", type: "failure" }]); setResults([]); };

  const changedRows = results.filter(r => r.changed);
  const displayed   = showAll ? results : results.slice(0, 10);

  return (
    <div style={{ background: "#fff", borderRadius: 8, padding: 24,
                  boxShadow: "0 2px 8px rgba(0,0,0,0.08)", marginBottom: 28 }}>

      <h3 style={{ margin: "0 0 4px", fontSize: 15 }}>What-If Simulation</h3>
      <p style={{ margin: "0 0 20px", fontSize: 12, color: "#666" }}>
        Apply scenario changes and instantly see the impact on service selection.
      </p>

      {/* Change builder */}
      <div style={{ marginBottom: 16 }}>
        {changes.map((c, idx) => (
          <div key={idx} style={{ display: "flex", gap: 10, marginBottom: 8, alignItems: "center" }}>
            <select
              value={c.train_id}
              onChange={e => updateChange(idx, "train_id", e.target.value)}
              style={{ padding: "7px 10px", borderRadius: 6, border: "1px solid #ccc",
                       fontSize: 13, minWidth: 110 }}
            >
              <option value="">Select train</option>
              {trainCodes.map(t => (
                <option key={t.train_id} value={t.train_id}>{t.train_code}</option>
              ))}
            </select>

            <select
              value={c.type}
              onChange={e => updateChange(idx, "type", e.target.value)}
              style={{ padding: "7px 10px", borderRadius: 6, border: "1px solid #ccc",
                       fontSize: 13, flex: 1 }}
            >
              {CHANGE_TYPES.map(ct => (
                <option key={ct.value} value={ct.value}>{ct.label}</option>
              ))}
            </select>

            {changes.length > 1 && (
              <button onClick={() => removeRow(idx)}
                style={{ background: "#f8d7da", border: "none", borderRadius: 6,
                         padding: "7px 12px", cursor: "pointer", color: "#721c24",
                         fontWeight: 700, fontSize: 13 }}>
                x
              </button>
            )}
          </div>
        ))}
      </div>

      {/* Action buttons */}
      <div style={{ display: "flex", gap: 10, marginBottom: 20 }}>
        <button onClick={addRow}
          style={{ padding: "8px 18px", borderRadius: 6, border: "1px dashed #aaa",
                   background: "#f8f9fa", cursor: "pointer", fontSize: 13 }}>
          + Add change
        </button>
        <button onClick={runSimulation} disabled={loading}
          style={{ padding: "8px 22px", borderRadius: 6, border: "none",
                   background: loading ? "#aaa" : "#1a1a2e", color: "#fff",
                   cursor: loading ? "default" : "pointer", fontWeight: 700, fontSize: 13 }}>
          {loading ? "Running..." : "Run Simulation"}
        </button>
        {results.length > 0 && (
          <button onClick={reset}
            style={{ padding: "8px 18px", borderRadius: 6, border: "1px solid #ccc",
                     background: "#fff", cursor: "pointer", fontSize: 13 }}>
            Reset
          </button>
        )}
      </div>

      {error && (
        <div style={{ background: "#f8d7da", borderRadius: 6, padding: 12,
                      color: "#721c24", fontSize: 13, marginBottom: 16 }}>
          {error}
        </div>
      )}

      {/* Impact summary */}
      {results.length > 0 && (
        <>
          <div style={{ display: "flex", gap: 12, marginBottom: 16, flexWrap: "wrap" }}>
            {[
              { label: "Trains changed",      value: changedRows.length,
                color: changedRows.length > 0 ? "#dc3545" : "#28a745" },
              { label: "Now in SERVICE",
                value: results.filter(r => r.new_decision === "SERVICE").length,
                color: "#28a745" },
              { label: "Now in MAINTENANCE",
                value: results.filter(r => r.new_decision === "MAINTENANCE").length,
                color: "#dc3545" },
            ].map(s => (
              <div key={s.label} style={{
                background: "#f8f9fa", borderRadius: 8, padding: "10px 18px",
                borderLeft: `4px solid ${s.color}`, fontSize: 13,
              }}>
                <span style={{ fontWeight: 700, fontSize: 20, color: s.color }}>{s.value}</span>
                <span style={{ marginLeft: 8, color: "#555" }}>{s.label}</span>
              </div>
            ))}
          </div>

          {/* Changed trains highlighted */}
          {changedRows.length > 0 && (
            <div style={{ marginBottom: 16 }}>
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 8, color: "#333" }}>
                Changed decisions:
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {changedRows.map(r => (
                  <div key={r.train_id} style={{
                    background: "#f8f9fa", borderRadius: 8, padding: "8px 14px",
                    border: "1px solid #dee2e6", fontSize: 12,
                  }}>
                    <strong>{r.train_code}</strong>
                    <span style={{ margin: "0 6px" }}>
                      <Badge value={r.base_decision} />
                    </span>
                    <span style={{ color: "#888", marginRight: 6 }}>to</span>
                    <Badge value={r.new_decision} />
                    <span style={{ marginLeft: 8, color: "#888" }}>
                      (<DeltaBadge delta={r.score_delta} />)
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Full results table */}
          <div style={{ overflowX: "auto", borderRadius: 6,
                        boxShadow: "0 1px 4px rgba(0,0,0,0.08)" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
              <thead>
                <tr style={{ background: "#1a1a2e", color: "#fff" }}>
                  {["Train", "Base Score", "Sim Score", "Delta",
                    "Base Decision", "New Decision", "Changed"].map(h => (
                    <th key={h} style={{ padding: "9px 12px", textAlign: "left",
                                         whiteSpace: "nowrap" }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {displayed.map((r, i) => (
                  <tr key={i} style={{
                    background: r.changed
                      ? (DECISION_COLOR[r.new_decision]?.bg || "#fff")
                      : (i % 2 === 0 ? "#fafafa" : "#fff"),
                    borderBottom: "1px solid #eee",
                  }}>
                    <td style={{ padding: "8px 12px", fontWeight: 600 }}>{r.train_code}</td>
                    <td style={{ padding: "8px 12px" }}>{r.base_score}</td>
                    <td style={{ padding: "8px 12px" }}>{r.new_score}</td>
                    <td style={{ padding: "8px 12px" }}><DeltaBadge delta={r.score_delta} /></td>
                    <td style={{ padding: "8px 12px" }}><Badge value={r.base_decision} /></td>
                    <td style={{ padding: "8px 12px" }}><Badge value={r.new_decision} /></td>
                    <td style={{ padding: "8px 12px", textAlign: "center" }}>
                      {r.changed ? (
                        <span style={{ color: "#dc3545", fontWeight: 700 }}>YES</span>
                      ) : (
                        <span style={{ color: "#28a745" }}>—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {results.length > 10 && (
            <button onClick={() => setShowAll(p => !p)}
              style={{ marginTop: 10, background: "none", border: "none",
                       color: "#1a1a2e", cursor: "pointer", fontSize: 13,
                       textDecoration: "underline" }}>
              {showAll ? "Show less" : `Show all ${results.length} trains`}
            </button>
          )}
        </>
      )}
    </div>
  );
}
