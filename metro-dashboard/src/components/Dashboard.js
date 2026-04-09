import { useEffect, useState } from "react";
import Metrics     from "./Metrics";
import TrainTable  from "./TrainTable";
import ScoreChart  from "./ScoreChart";
import DepotMap    from "./DepotMap";
import RiskChart   from "./RiskChart";
import WhatIfPanel  from "./WhatIfPanel";
import ExplainPanel from "./ExplainPanel";
import AIOverview   from "./AIOverview";

const API     = "http://127.0.0.1:8000";
const FILTERS = ["ALL", "SERVICE", "STANDBY", "IBL"];

const TAB = (active) => ({
  padding: "8px 20px", borderRadius: 20, border: "none",
  cursor: "pointer", fontWeight: 600, fontSize: 13,
  background: active ? "#1a1a2e" : "#e9ecef",
  color:      active ? "#fff"    : "#555",
  transition: "all 0.2s",
});

export default function Dashboard() {
  const [trains,  setTrains]  = useState([]);
  const [metrics, setMetrics] = useState({});
  const [depot,   setDepot]   = useState([]);
  const [alerts,  setAlerts]  = useState([]);
  const [filter,  setFilter]  = useState("ALL");
  const [tab,     setTab]     = useState("induction");
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState(null);

  useEffect(() => {
    Promise.all([
      fetch(`${API}/trains`).then(r  => r.json()),
      fetch(`${API}/metrics`).then(r => r.json()),
      fetch(`${API}/depot`).then(r   => r.json()),
      fetch(`${API}/alerts`).then(r  => r.json()),
    ])
      .then(([t, m, d, a]) => { setTrains(t); setMetrics(m); setDepot(d); setAlerts(a); })
      .catch(() => setError("Cannot reach API — run: cd backend && python -m uvicorn api:app --reload"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div style={{ fontFamily: "'Segoe UI', sans-serif", background: "#f0f2f5", minHeight: "100vh" }}>

      {/* Top nav bar */}
      <div style={{
        background: "#1a1a2e", color: "#fff", padding: "0 32px",
        display: "flex", alignItems: "center", gap: 16, height: 56,
        boxShadow: "0 2px 8px rgba(0,0,0,0.3)",
      }}>
        <span style={{ fontSize: 22 }}>🚇</span>
        <div>
          <div style={{ fontWeight: 700, fontSize: 15, letterSpacing: 0.5 }}>
            KMRL — Induction Planning System
          </div>
          <div style={{ fontSize: 11, opacity: 0.7 }}>
            Kochi Metro Rail Ltd · Nightly Rake Scheduling · 21:00–23:00 IST
          </div>
        </div>
        <div style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
          {["induction", "alerts", "aiview", "explain", "whatif"].map(t => (
            <button key={t} onClick={() => setTab(t)} style={{
              ...TAB(tab === t),
              borderRadius: 6, padding: "6px 16px",
            }}>
              {t === "induction" ? "Induction List"
               : t === "alerts"  ? `Alerts ${alerts.length > 0 ? `(${alerts.length})` : ""}`
               : t === "aiview"  ? "AI Overview"
               : t === "explain" ? "AI Explain"
               : "What-If"}
            </button>
          ))}
        </div>
      </div>

      <div style={{ padding: "24px 32px" }}>
        {loading && <p style={{ color: "#555" }}>Loading induction data...</p>}
        {error && (
          <div style={{
            background: "#f8d7da", border: "1px solid #dc3545",
            borderRadius: 8, padding: 16, color: "#721c24", marginBottom: 20,
          }}>{error}</div>
        )}

        {!loading && !error && (
          <>
            <Metrics metrics={metrics} />

            {/* INDUCTION LIST TAB */}
            {tab === "induction" && (
              <>
                <ScoreChart trains={trains} />
                <RiskChart  trains={trains} />
                <DepotMap   depot={depot} />
                <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
                  {FILTERS.map(f => (
                    <button key={f} style={TAB(filter === f)} onClick={() => setFilter(f)}>
                      {f}
                    </button>
                  ))}
                </div>
                <TrainTable trains={trains} filter={filter} />
              </>
            )}

            {/* ALERTS TAB */}
            {tab === "alerts" && (
              <div style={{ background: "#fff", borderRadius: 8, padding: 24,
                            boxShadow: "0 2px 8px rgba(0,0,0,0.08)" }}>
                <h3 style={{ margin: "0 0 16px", fontSize: 15, color: "#1a1a2e" }}>
                  Active Conflict Alerts — Supervisor Action Required
                </h3>
                {alerts.length === 0 ? (
                  <p style={{ color: "#28a745" }}>No active conflicts. All rakes clear.</p>
                ) : alerts.map((a, i) => (
                  <div key={i} style={{
                    borderLeft: `4px solid ${a.final_decision === "IBL" ? "#dc3545" : "#ffc107"}`,
                    background: "#f8f9fa", borderRadius: 6, padding: "12px 16px",
                    marginBottom: 12,
                  }}>
                    <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 6 }}>
                      <strong style={{ fontSize: 14 }}>{a.train_code}</strong>
                      <span style={{
                        background: a.final_decision === "IBL" ? "#dc3545" : "#ffc107",
                        color: a.final_decision === "IBL" ? "#fff" : "#333",
                        padding: "2px 10px", borderRadius: 10, fontSize: 11, fontWeight: 700,
                      }}>{a.final_decision}</span>
                      {a.must_induct && (
                        <span style={{
                          background: "#dc3545", color: "#fff",
                          padding: "2px 10px", borderRadius: 10, fontSize: 11, fontWeight: 700,
                        }}>MUST-INDUCT</span>
                      )}
                      {a.sla_breach_risk === "HIGH" && (
                        <span style={{
                          background: "#fd7e14", color: "#fff",
                          padding: "2px 10px", borderRadius: 10, fontSize: 11, fontWeight: 700,
                        }}>SLA HIGH RISK</span>
                      )}
                    </div>
                    {a.conflict_alerts.split(" | ").map((msg, j) => (
                      <div key={j} style={{
                        fontSize: 12, color: msg.startsWith("CRITICAL") ? "#721c24" : "#555",
                        fontWeight: msg.startsWith("CRITICAL") ? 700 : 400,
                        marginBottom: 3,
                      }}>
                        {msg.startsWith("CRITICAL") ? "🔴 " : msg.startsWith("CONFLICT") ? "🟠 " : "🟡 "}
                        {msg}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}

            {/* AI OVERVIEW TAB */}
            {tab === "aiview" && <AIOverview />}

            {/* EXPLAIN TAB */}
            {tab === "explain" && <ExplainPanel />}

            {/* WHAT-IF TAB */}
            {tab === "whatif" && (
              <WhatIfPanel
                trainCodes={trains.map(t => ({ train_id: t.train_id, train_code: t.train_code }))}
              />
            )}
          </>
        )}
      </div>
    </div>
  );
}
