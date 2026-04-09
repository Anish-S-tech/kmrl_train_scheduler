import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ReferenceLine, Cell, ResponsiveContainer,
  Legend, Line, Area, AreaChart,
} from "recharts";

const API = "http://127.0.0.1:8000";

const RISK_COLOR  = { HIGH: "#dc3545", MEDIUM: "#ffc107", LOW: "#28a745" };
const RUL_COLOR   = (d) => d < 7 ? "#dc3545" : d < 20 ? "#ffc107" : "#28a745";

const RiskTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div style={{ background: "#fff", border: "1px solid #ddd", borderRadius: 6,
                  padding: "10px 14px", fontSize: 12 }}>
      <strong>{d.train_code}</strong>
      <div>Risk: <span style={{ color: RISK_COLOR[d.risk_label], fontWeight: 700 }}>{d.risk_label}</span></div>
      <div>Probability: {(d.risk_probability * 100).toFixed(1)}%</div>
      <div>RUL: <strong>{d.rul_days ?? "—"} days</strong></div>
      <div>ML Penalty: -{d.ml_penalty}</div>
    </div>
  );
};

const RulTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const d = payload[0].payload;
  return (
    <div style={{ background: "#fff", border: "1px solid #ddd", borderRadius: 6,
                  padding: "10px 14px", fontSize: 12 }}>
      <strong>{d.train_code}</strong>
      <div>RUL: <strong style={{ color: RUL_COLOR(d.rul_days) }}>{d.rul_days} days</strong></div>
      <div>Risk: <span style={{ color: RISK_COLOR[d.risk_label] }}>{d.risk_label}</span></div>
    </div>
  );
};

export default function RiskChart({ trains }) {
  const [rul,       setRul]       = useState([]);
  const [trend,     setTrend]     = useState([]);
  const [activeTab, setActiveTab] = useState("risk");

  useEffect(() => {
    fetch(`${API}/ml/rul`).then(r => r.json()).then(setRul).catch(() => {});
    fetch(`${API}/ml/fleet_trend`).then(r => r.json()).then(setTrend).catch(() => {});
  }, []);

  if (!trains.length) return null;

  const riskData = [...trains]
    .filter(t => t.risk_probability != null)
    .sort((a, b) => b.risk_probability - a.risk_probability);

  const rulData = [...rul].sort((a, b) => a.rul_days - b.rul_days);

  const TAB = (key) => ({
    padding: "6px 16px", borderRadius: 16, border: "none",
    cursor: "pointer", fontSize: 12, fontWeight: 600,
    background: activeTab === key ? "#1a1a2e" : "#e9ecef",
    color:      activeTab === key ? "#fff"    : "#555",
  });

  return (
    <div style={{ background: "#fff", borderRadius: 8, padding: 20,
                  boxShadow: "0 2px 8px rgba(0,0,0,0.08)", marginBottom: 28 }}>

      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between",
                    alignItems: "flex-start", marginBottom: 16 }}>
        <div>
          <h3 style={{ margin: "0 0 4px", fontSize: 15 }}>Predictive Maintenance — ML Risk Engine</h3>
          <p style={{ margin: 0, fontSize: 12, color: "#666" }}>
            Random Forest · 23 features · 90-day time-series · Temporal train/test split
          </p>
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <button style={TAB("risk")}  onClick={() => setActiveTab("risk")}>Failure Risk</button>
          <button style={TAB("rul")}   onClick={() => setActiveTab("rul")}>RUL</button>
          <button style={TAB("trend")} onClick={() => setActiveTab("trend")}>Fleet Trend</button>
        </div>
      </div>

      {/* Summary pills */}
      <div style={{ display: "flex", gap: 10, marginBottom: 16, flexWrap: "wrap" }}>
        {["HIGH", "MEDIUM", "LOW"].map(level => {
          const count = riskData.filter(t => t.risk_label === level).length;
          return (
            <span key={level} style={{
              background: RISK_COLOR[level], color: level === "MEDIUM" ? "#333" : "#fff",
              padding: "3px 14px", borderRadius: 12, fontWeight: 700, fontSize: 12,
            }}>
              {level}: {count} rakes
            </span>
          );
        })}
        {rul.length > 0 && (
          <span style={{
            background: "#dc3545", color: "#fff",
            padding: "3px 14px", borderRadius: 12, fontWeight: 700, fontSize: 12,
          }}>
            Critical RUL (&lt;7d): {rul.filter(r => r.rul_days < 7).length} rakes
          </span>
        )}
      </div>

      {/* Panel: Failure Risk */}
      {activeTab === "risk" && (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={riskData} margin={{ top: 4, right: 16, left: 0, bottom: 40 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="train_code" angle={-60} textAnchor="end" tick={{ fontSize: 10 }} />
            <YAxis domain={[0, 1]} tickFormatter={v => `${(v * 100).toFixed(0)}%`} tick={{ fontSize: 11 }} />
            <Tooltip content={<RiskTooltip />} />
            <ReferenceLine y={0.65} stroke="#dc3545" strokeDasharray="4 2"
                           label={{ value: "High", position: "right", fontSize: 10 }} />
            <ReferenceLine y={0.35} stroke="#ffc107" strokeDasharray="4 2"
                           label={{ value: "Med",  position: "right", fontSize: 10 }} />
            <Bar dataKey="risk_probability" radius={[3, 3, 0, 0]}>
              {riskData.map((t, i) => (
                <Cell key={i} fill={RISK_COLOR[t.risk_label] || "#aaa"} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}

      {/* Panel: Remaining Useful Life */}
      {activeTab === "rul" && (
        <>
          <p style={{ fontSize: 12, color: "#666", margin: "0 0 12px" }}>
            Estimated days until next IBL event based on bogie wear rate and historical failure patterns.
            Red &lt;7 days · Orange &lt;20 days · Green safe.
          </p>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={rulData} margin={{ top: 4, right: 16, left: 0, bottom: 40 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="train_code" angle={-60} textAnchor="end" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} label={{ value: "Days", angle: -90, position: "insideLeft", fontSize: 11 }} />
              <Tooltip content={<RulTooltip />} />
              <ReferenceLine y={7}  stroke="#dc3545" strokeDasharray="4 2"
                             label={{ value: "Critical", position: "right", fontSize: 10 }} />
              <ReferenceLine y={20} stroke="#ffc107" strokeDasharray="4 2"
                             label={{ value: "Warning",  position: "right", fontSize: 10 }} />
              <Bar dataKey="rul_days" radius={[3, 3, 0, 0]}>
                {rulData.map((r, i) => (
                  <Cell key={i} fill={RUL_COLOR(r.rul_days)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </>
      )}

      {/* Panel: Fleet Risk Trend */}
      {activeTab === "trend" && (
        <>
          <p style={{ fontSize: 12, color: "#666", margin: "0 0 12px" }}>
            Fleet-wide average failure risk probability over the 90-day training window.
            Shaded band shows min/max range across all 25 rakes.
          </p>
          <ResponsiveContainer width="100%" height={240}>
            <AreaChart data={trend} margin={{ top: 4, right: 16, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="day" tick={{ fontSize: 10 }} label={{ value: "Day", position: "insideBottom", offset: -2, fontSize: 11 }} />
              <YAxis domain={[0, 1]} tickFormatter={v => `${(v * 100).toFixed(0)}%`} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v, n) => [`${(v * 100).toFixed(1)}%`, n]} />
              <Legend verticalAlign="top" height={28} iconSize={10} />
              <Area type="monotone" dataKey="max_risk" stroke="none"
                    fill="#f8d7da" fillOpacity={0.5} name="Max risk" />
              <Area type="monotone" dataKey="min_risk" stroke="none"
                    fill="#fff" fillOpacity={1} name="Min risk" />
              <Line type="monotone" dataKey="avg_risk" stroke="#1a1a2e"
                    strokeWidth={2} dot={false} name="Avg risk" />
              <ReferenceLine y={0.65} stroke="#dc3545" strokeDasharray="4 2" />
              <ReferenceLine y={0.35} stroke="#ffc107" strokeDasharray="4 2" />
            </AreaChart>
          </ResponsiveContainer>
        </>
      )}
    </div>
  );
}
