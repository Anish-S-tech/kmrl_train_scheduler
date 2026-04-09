import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000";

const DECISION_STYLE = {
  SERVICE: { bg: "#d4edda", badge: "#28a745", text: "#fff" },
  STANDBY: { bg: "#fff3cd", badge: "#ffc107", text: "#333" },
  IBL:     { bg: "#f8d7da", badge: "#dc3545", text: "#fff" },
};

function Badge({ value }) {
  const s = DECISION_STYLE[value] || { badge: "#aaa", text: "#fff" };
  return (
    <span style={{
      background: s.badge, color: s.text,
      padding: "2px 10px", borderRadius: 12,
      fontSize: 11, fontWeight: 700,
    }}>{value}</span>
  );
}

function FactorList({ items, positive }) {
  if (!items || items === "[]") return null;
  // Parse the Python list string
  let parsed = [];
  try {
    parsed = JSON.parse(items.replace(/'/g, '"'));
  } catch {
    return null;
  }
  if (!parsed.length) return null;

  return (
    <div style={{ marginTop: 6 }}>
      {parsed.map((reason, i) => (
        <div key={i} style={{
          display: "flex", alignItems: "flex-start", gap: 6,
          fontSize: 12, marginBottom: 3, color: "#333",
        }}>
          <span style={{ color: positive ? "#28a745" : "#fd7e14", fontWeight: 700, flexShrink: 0 }}>
            {positive ? "+" : "-"}
          </span>
          {reason}
        </div>
      ))}
    </div>
  );
}

export default function ExplainPanel() {
  const [data,    setData]    = useState([]);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState(null);
  const [filter,  setFilter]  = useState("ALL");
  const [search,  setSearch]  = useState("");

  useEffect(() => {
    fetch(`${API}/ai-explanations`)
      .then(r => r.json())
      .then(setData)
      .catch(() => setError("Cannot reach /ai-explanations endpoint"))
      .finally(() => setLoading(false));
  }, []);

  const visible = data
    .filter(d => filter === "ALL" || d.final_decision === filter)
    .filter(d => d.train_code.toLowerCase().includes(search.toLowerCase()));

  const TAB = (key) => ({
    padding: "6px 16px", borderRadius: 16, border: "none",
    cursor: "pointer", fontSize: 12, fontWeight: 600,
    background: filter === key ? "#1a1a2e" : "#e9ecef",
    color:      filter === key ? "#fff"    : "#555",
  });

  return (
    <div style={{ background: "#fff", borderRadius: 8, padding: 24,
                  boxShadow: "0 2px 8px rgba(0,0,0,0.08)", marginBottom: 28 }}>

      {/* Header */}
      <div style={{ marginBottom: 16 }}>
        <h3 style={{ margin: "0 0 4px", fontSize: 15 }}>
          Explainable AI — Why Each Rake Was Selected
        </h3>
        <p style={{ margin: 0, fontSize: 12, color: "#666" }}>
          SHAP (SHapley Additive exPlanations) · Gradient Boosting model ·
          Each factor shows its contribution to the AI decision
        </p>
      </div>

      {/* Controls */}
      <div style={{ display: "flex", gap: 10, marginBottom: 20, flexWrap: "wrap", alignItems: "center" }}>
        {["ALL", "SERVICE", "STANDBY", "IBL"].map(f => (
          <button key={f} style={TAB(f)} onClick={() => setFilter(f)}>{f}</button>
        ))}
        <input
          placeholder="Search rake..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          style={{
            marginLeft: "auto", padding: "6px 12px", borderRadius: 16,
            border: "1px solid #ddd", fontSize: 12, outline: "none",
          }}
        />
      </div>

      {loading && <p style={{ color: "#555", fontSize: 13 }}>Loading explanations...</p>}
      {error   && <p style={{ color: "#dc3545", fontSize: 13 }}>{error}</p>}

      {/* Cards grid */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))", gap: 14 }}>
        {visible.map((d, i) => {
          const ds = DECISION_STYLE[d.final_decision] || DECISION_STYLE.STANDBY;
          return (
            <div key={i} style={{
              background: ds.bg, borderRadius: 8,
              border: `1px solid ${ds.badge}33`,
              padding: "14px 16px",
              boxShadow: "0 1px 4px rgba(0,0,0,0.06)",
            }}>
              {/* Card header */}
              <div style={{ display: "flex", justifyContent: "space-between",
                            alignItems: "center", marginBottom: 8 }}>
                <div>
                  <span style={{ fontWeight: 700, fontSize: 15 }}>{d.train_code}</span>
                  <span style={{
                    marginLeft: 8, fontSize: 11, color: "#666",
                    background: d.depot === "DepotA" ? "#e8f4fd" : "#fef9e7",
                    padding: "1px 7px", borderRadius: 8,
                  }}>{d.depot}</span>
                </div>
                <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                  <span style={{ fontSize: 12, color: "#555" }}>
                    {(d.service_prob * 100).toFixed(0)}%
                  </span>
                  <Badge value={d.final_decision} />
                </div>
              </div>

              {/* Summary sentence */}
              <p style={{
                fontSize: 12, color: "#333", margin: "0 0 10px",
                fontStyle: "italic", lineHeight: 1.5,
              }}>
                {d.summary}
              </p>

              {/* Positive factors */}
              <FactorList items={d.positive_factors} positive={true} />

              {/* Negative factors */}
              <FactorList items={d.negative_factors} positive={false} />
            </div>
          );
        })}
      </div>

      {visible.length === 0 && !loading && (
        <p style={{ color: "#888", fontSize: 13, textAlign: "center", padding: 20 }}>
          No rakes match the current filter.
        </p>
      )}
    </div>
  );
}
