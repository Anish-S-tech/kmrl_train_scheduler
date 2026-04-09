import { useState } from "react";

const DECISION_BG = { SERVICE: "#d4edda", STANDBY: "#fff3cd", IBL: "#f8d7da" };
const BADGE_STYLE = {
  SERVICE: { background: "#28a745", color: "#fff" },
  STANDBY: { background: "#ffc107", color: "#333" },
  IBL:     { background: "#dc3545", color: "#fff" },
};
const SLA_COLOR = { HIGH: "#dc3545", MEDIUM: "#fd7e14", LOW: "#28a745" };
const RISK_COLOR = { HIGH: "#dc3545", MEDIUM: "#ffc107", LOW: "#28a745" };

const COLS = [
  { key: "rank",             label: "Rank" },
  { key: "train_code",       label: "Rake" },
  { key: "depot",            label: "Depot" },
  { key: "score",            label: "Score" },
  { key: "adjusted_score",   label: "Adj. Score" },
  { key: "slot",             label: "Slot" },
  { key: "shunting_hops",    label: "Hops" },
  { key: "brand_priority",   label: "Brand" },
  { key: "sla_breach_risk",  label: "SLA Risk" },
  { key: "cleaning",         label: "Cleaning" },
  { key: "risk_label",       label: "Fail Risk" },
  { key: "risk_probability", label: "Risk %" },
  { key: "final_decision",   label: "Decision" },
];

function Badge({ value, styleMap }) {
  const s = styleMap[value] || { background: "#aaa", color: "#fff" };
  return (
    <span style={{ ...s, padding: "2px 10px", borderRadius: 12, fontSize: 11, fontWeight: 700 }}>
      {value}
    </span>
  );
}

export default function TrainTable({ trains, filter }) {
  const [sortKey, setSortKey] = useState("rank");
  const [sortAsc, setSortAsc] = useState(true);
  const [showAlerts, setShowAlerts] = useState(null);

  const visible = trains
    .filter(t => filter === "ALL" || t.final_decision === filter)
    .sort((a, b) => {
      const av = a[sortKey], bv = b[sortKey];
      if (av === bv) return 0;
      return (av < bv ? -1 : 1) * (sortAsc ? 1 : -1);
    });

  const handleSort = (key) => {
    if (key === sortKey) setSortAsc(a => !a);
    else { setSortKey(key); setSortAsc(true); }
  };

  return (
    <>
      {/* Conflict alert modal */}
      {showAlerts && (
        <div style={{
          position: "fixed", top: 0, left: 0, right: 0, bottom: 0,
          background: "rgba(0,0,0,0.5)", zIndex: 1000,
          display: "flex", alignItems: "center", justifyContent: "center",
        }} onClick={() => setShowAlerts(null)}>
          <div style={{
            background: "#fff", borderRadius: 10, padding: 24, maxWidth: 560,
            boxShadow: "0 8px 32px rgba(0,0,0,0.2)",
          }} onClick={e => e.stopPropagation()}>
            <h3 style={{ margin: "0 0 12px", color: "#1a1a2e" }}>
              Conflict Alerts — {showAlerts.train_code}
            </h3>
            {showAlerts.conflict_alerts.split(" | ").map((a, i) => (
              <div key={i} style={{
                background: a.startsWith("CRITICAL") ? "#f8d7da" : "#fff3cd",
                border: `1px solid ${a.startsWith("CRITICAL") ? "#dc3545" : "#ffc107"}`,
                borderRadius: 6, padding: "8px 12px", marginBottom: 8, fontSize: 13,
              }}>{a}</div>
            ))}
            <button onClick={() => setShowAlerts(null)} style={{
              marginTop: 8, padding: "8px 20px", background: "#1a1a2e",
              color: "#fff", border: "none", borderRadius: 6, cursor: "pointer",
            }}>Close</button>
          </div>
        </div>
      )}

      <div style={{ overflowX: "auto", borderRadius: 8, boxShadow: "0 2px 8px rgba(0,0,0,0.1)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
          <thead>
            <tr>
              {COLS.map(c => (
                <th key={c.key} onClick={() => handleSort(c.key)} style={{
                  padding: "10px 12px", background: "#1a1a2e", color: "#fff",
                  cursor: "pointer", userSelect: "none", whiteSpace: "nowrap",
                  borderBottom: "2px solid #444", textAlign: "left",
                }}>
                  {c.label} {sortKey === c.key ? (sortAsc ? "▲" : "▼") : ""}
                </th>
              ))}
              <th style={{ padding: "10px 12px", background: "#1a1a2e", color: "#fff" }}>Alerts</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((t, idx) => (
              <tr key={idx} style={{
                background: DECISION_BG[t.final_decision] || "#fff",
                borderBottom: "1px solid #ddd",
              }}>
                {COLS.map(c => (
                  <td key={c.key} style={{ padding: "8px 12px" }}>
                    {c.key === "final_decision" ? (
                      <Badge value={t.final_decision} styleMap={BADGE_STYLE} />
                    ) : c.key === "sla_breach_risk" ? (
                      <span style={{ color: SLA_COLOR[t.sla_breach_risk] || "#555", fontWeight: 600 }}>
                        {t.sla_breach_risk || "—"}
                      </span>
                    ) : c.key === "risk_label" ? (
                      <span style={{ color: RISK_COLOR[t.risk_label] || "#555", fontWeight: 600 }}>
                        {t.risk_label || "—"}
                      </span>
                    ) : c.key === "risk_probability" ? (
                      `${((t.risk_probability ?? 0) * 100).toFixed(0)}%`
                    ) : c.key === "cleaning" ? (
                      <span style={{
                        color: t.cleaning === "MISSED" ? "#dc3545"
                             : t.cleaning === "COMPLETED" ? "#28a745" : "#856404",
                        fontWeight: 600,
                      }}>{t.cleaning}</span>
                    ) : c.key === "depot" ? (
                      <span style={{
                        background: t.depot === "DepotA" ? "#e8f4fd" : "#fef9e7",
                        padding: "2px 8px", borderRadius: 10, fontSize: 11, fontWeight: 600,
                      }}>{t.depot}</span>
                    ) : (
                      t[c.key] ?? "—"
                    )}
                  </td>
                ))}
                <td style={{ padding: "8px 12px" }}>
                  {t.conflict_alerts && t.conflict_alerts !== "None" ? (
                    <button onClick={() => setShowAlerts(t)} style={{
                      background: "#dc3545", color: "#fff", border: "none",
                      borderRadius: 10, padding: "2px 10px", fontSize: 11,
                      cursor: "pointer", fontWeight: 700,
                    }}>
                      View
                    </button>
                  ) : (
                    <span style={{ color: "#28a745", fontSize: 11 }}>Clear</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
