import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

const DECISION_COLOR = {
  SERVICE: { bg: "#d4edda", border: "#28a745", badge: "#28a745", text: "#fff" },
  STANDBY: { bg: "#fff9e6", border: "#ffc107", badge: "#ffc107", text: "#333" },
  IBL:     { bg: "#fde8e8", border: "#dc3545", badge: "#dc3545", text: "#fff" },
};

const RISK_COLOR = (p) =>
  p > 0.7 ? "#dc3545" : p > 0.4 ? "#fd7e14" : "#28a745";

const RISK_LABEL = (p) =>
  p > 0.7 ? "High Risk" : p > 0.4 ? "Moderate" : "Safe";

function parseList(str) {
  if (!str || str === "[]") return [];
  try { return JSON.parse(str.replace(/'/g, '"')); }
  catch { return []; }
}

function TrainCard({ train }) {
  const [expanded, setExpanded] = useState(false);
  const dc       = DECISION_COLOR[train.final_decision] || DECISION_COLOR.STANDBY;
  const riskProb = parseFloat(train.service_prob) || 0;
  const failProb = 1 - riskProb;
  const pos      = parseList(train.positive_factors);
  const neg      = parseList(train.negative_factors);

  return (
    <div style={{
      background: dc.bg, border: `1.5px solid ${dc.border}`,
      borderRadius: 10, padding: "16px", display: "flex",
      flexDirection: "column", gap: 8,
      boxShadow: "0 2px 6px rgba(0,0,0,0.07)",
      transition: "transform 0.15s",
    }}
      onMouseEnter={e => e.currentTarget.style.transform = "translateY(-2px)"}
      onMouseLeave={e => e.currentTarget.style.transform = "translateY(0)"}
    >
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <span style={{ fontSize: 16, fontWeight: 700 }}>🚆 {train.train_code}</span>
          <span style={{
            marginLeft: 8, fontSize: 10, fontWeight: 600,
            background: train.depot === "DepotA" ? "#dbeafe" : "#fef9c3",
            color: "#333", padding: "2px 7px", borderRadius: 8,
          }}>{train.depot}</span>
        </div>
        <span style={{
          background: dc.badge, color: dc.text,
          padding: "3px 10px", borderRadius: 12,
          fontSize: 11, fontWeight: 700,
        }}>{train.final_decision}</span>
      </div>

      {/* Metrics row */}
      <div style={{ display: "flex", gap: 10 }}>
        <div style={{
          flex: 1, background: "rgba(255,255,255,0.6)", borderRadius: 8,
          padding: "8px 10px", textAlign: "center",
        }}>
          <div style={{ fontSize: 18, fontWeight: 700, color: RISK_COLOR(failProb) }}>
            {(failProb * 100).toFixed(0)}%
          </div>
          <div style={{ fontSize: 10, color: "#555" }}>Failure Chance</div>
          <div style={{ fontSize: 10, fontWeight: 600, color: RISK_COLOR(failProb) }}>
            {RISK_LABEL(failProb)}
          </div>
        </div>
        <div style={{
          flex: 1, background: "rgba(255,255,255,0.6)", borderRadius: 8,
          padding: "8px 10px", textAlign: "center",
        }}>
          <div style={{ fontSize: 18, fontWeight: 700, color: dc.badge === "#ffc107" ? "#856404" : dc.badge }}>
            {(riskProb * 100).toFixed(0)}%
          </div>
          <div style={{ fontSize: 10, color: "#555" }}>AI Confidence</div>
          <div style={{ fontSize: 10, fontWeight: 600, color: "#555" }}>for service</div>
        </div>
      </div>

      {/* Summary */}
      <p style={{ fontSize: 11, color: "#444", margin: 0, fontStyle: "italic", lineHeight: 1.5 }}>
        {train.summary}
      </p>

      {/* Expand toggle */}
      <button onClick={() => setExpanded(e => !e)} style={{
        background: "none", border: `1px solid ${dc.border}`, borderRadius: 8,
        padding: "4px 0", cursor: "pointer", fontSize: 11,
        color: dc.badge === "#ffc107" ? "#856404" : dc.badge, fontWeight: 600,
      }}>
        {expanded ? "Hide reasons ▲" : "Why? ▼"}
      </button>

      {expanded && (
        <div style={{ fontSize: 11, lineHeight: 1.7 }}>
          {pos.map((r, i) => (
            <div key={i} style={{ color: "#155724" }}>✔ {r}</div>
          ))}
          {neg.map((r, i) => (
            <div key={i} style={{ color: "#856404" }}>⚠ {r}</div>
          ))}
          {pos.length === 0 && neg.length === 0 && (
            <div style={{ color: "#888" }}>No significant factors detected.</div>
          )}
        </div>
      )}
    </div>
  );
}

function StorySummary({ data }) {
  const service  = data.filter(d => d.final_decision === "SERVICE").length;
  const ibl      = data.filter(d => d.final_decision === "IBL").length;
  const standby  = data.filter(d => d.final_decision === "STANDBY").length;
  const highRisk = data.filter(d => (1 - parseFloat(d.service_prob || 0)) > 0.7).length;
  const avgConf  = data.length
    ? (data.reduce((s, d) => s + parseFloat(d.service_prob || 0), 0) / data.length * 100).toFixed(0)
    : 0;

  return (
    <div style={{
      background: "#1a1a2e", color: "#fff", borderRadius: 10,
      padding: "20px 24px", marginBottom: 24,
    }}>
      <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 8 }}>
        AI System Summary — Tonight's Induction Plan
      </div>
      <p style={{ margin: "0 0 12px", fontSize: 13, opacity: 0.9, lineHeight: 1.7 }}>
        Out of <strong>{data.length}</strong> rakes, the AI has selected{" "}
        <strong style={{ color: "#90ee90" }}>{service} for revenue service</strong>,{" "}
        placed <strong style={{ color: "#ffd700" }}>{standby} on standby</strong>, and{" "}
        held <strong style={{ color: "#ff6b6b" }}>{ibl} in the Inspection Bay Line (IBL)</strong>.{" "}
        {highRisk > 0
          ? `${highRisk} rake${highRisk > 1 ? "s are" : " is"} flagged as high failure risk — the AI recommends keeping ${highRisk > 1 ? "them" : "it"} off service tonight.`
          : "No rakes are at high failure risk tonight."}
        {" "}Average AI confidence across the fleet is <strong>{avgConf}%</strong>.
      </p>
      <div style={{ display: "flex", gap: 20, flexWrap: "wrap" }}>
        {[
          { label: "In Service",  value: service,  color: "#90ee90" },
          { label: "Standby",     value: standby,  color: "#ffd700" },
          { label: "IBL",         value: ibl,      color: "#ff6b6b" },
          { label: "High Risk",   value: highRisk, color: "#ff6b6b" },
          { label: "Avg AI Conf", value: `${avgConf}%`, color: "#87ceeb" },
        ].map(s => (
          <div key={s.label} style={{ textAlign: "center" }}>
            <div style={{ fontSize: 22, fontWeight: 700, color: s.color }}>{s.value}</div>
            <div style={{ fontSize: 11, opacity: 0.75 }}>{s.label}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function AIOverview() {
  const [data,    setData]    = useState([]);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState(null);
  const [filter,  setFilter]  = useState("ALL");
  const [sort,    setSort]    = useState("decision");

  useEffect(() => {
    fetch(`${API}/ai-explanations`)
      .then(r => r.json())
      .then(setData)
      .catch(() => setError("Cannot reach /ai-explanations"))
      .finally(() => setLoading(false));
  }, []);

  const sorted = [...data]
    .filter(d => filter === "ALL" || d.final_decision === filter)
    .sort((a, b) => {
      if (sort === "decision") {
        const order = { SERVICE: 0, STANDBY: 1, IBL: 2 };
        return (order[a.final_decision] ?? 3) - (order[b.final_decision] ?? 3);
      }
      if (sort === "confidence")
        return parseFloat(b.service_prob) - parseFloat(a.service_prob);
      if (sort === "risk")
        return (1 - parseFloat(a.service_prob)) - (1 - parseFloat(b.service_prob));
      return 0;
    });

  const CTRL = (active) => ({
    padding: "6px 14px", borderRadius: 16, border: "none",
    cursor: "pointer", fontSize: 12, fontWeight: 600,
    background: active ? "#1a1a2e" : "#e9ecef",
    color:      active ? "#fff"    : "#555",
  });

  return (
    <div>
      {loading && <p style={{ color: "#555" }}>Loading AI overview...</p>}
      {error   && <p style={{ color: "#dc3545" }}>{error}</p>}

      {!loading && !error && (
        <>
          <StorySummary data={data} />

          {/* Controls */}
          <div style={{ display: "flex", gap: 8, marginBottom: 20, flexWrap: "wrap", alignItems: "center" }}>
            <span style={{ fontSize: 12, color: "#555", fontWeight: 600 }}>Filter:</span>
            {["ALL", "SERVICE", "STANDBY", "IBL"].map(f => (
              <button key={f} style={CTRL(filter === f)} onClick={() => setFilter(f)}>{f}</button>
            ))}
            <span style={{ marginLeft: 16, fontSize: 12, color: "#555", fontWeight: 600 }}>Sort:</span>
            {[["decision", "Decision"], ["confidence", "AI Confidence"], ["risk", "Failure Risk"]].map(([k, l]) => (
              <button key={k} style={CTRL(sort === k)} onClick={() => setSort(k)}>{l}</button>
            ))}
            <span style={{ marginLeft: "auto", fontSize: 12, color: "#888" }}>
              {sorted.length} rakes shown
            </span>
          </div>

          {/* Card grid */}
          <div style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
            gap: 16,
          }}>
            {sorted.map((d, i) => <TrainCard key={i} train={d} />)}
          </div>
        </>
      )}
    </div>
  );
}
