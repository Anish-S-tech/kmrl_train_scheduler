const STYLES = {
  SERVICE: { background: "#d4edda", border: "1px solid #28a745", color: "#155724" },
  STANDBY: { background: "#fff3cd", border: "1px solid #ffc107", color: "#856404" },
  IBL:     { background: "#f8d7da", border: "1px solid #dc3545", color: "#721c24" },
  ALERT:   { background: "#fff3cd", border: "1px solid #fd7e14", color: "#7d3c00" },
  KPI_OK:  { background: "#d1ecf1", border: "1px solid #17a2b8", color: "#0c5460" },
  KPI_BAD: { background: "#f8d7da", border: "1px solid #dc3545", color: "#721c24" },
  DEFAULT: { background: "#e2e3e5", border: "1px solid #6c757d", color: "#383d41" },
};

function Card({ label, value, type = "DEFAULT", sub }) {
  const s = STYLES[type] || STYLES.DEFAULT;
  return (
    <div style={{
      ...s, borderRadius: 8, padding: "14px 20px", minWidth: 120,
      textAlign: "center", boxShadow: "0 2px 6px rgba(0,0,0,0.08)",
    }}>
      <div style={{ fontSize: 26, fontWeight: 700 }}>{value}</div>
      <div style={{ fontSize: 12, marginTop: 3 }}>{label}</div>
      {sub && <div style={{ fontSize: 11, opacity: 0.75, marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

export default function Metrics({ metrics }) {
  if (!metrics.total) return null;
  const kpiOk = metrics.kpi_30day_avg >= metrics.kpi_target;
  return (
    <div>
      {/* Planning context banner */}
      <div style={{
        background: "#1a1a2e", color: "#fff", borderRadius: 8,
        padding: "10px 18px", marginBottom: 16, fontSize: 13,
        display: "flex", gap: 24, flexWrap: "wrap", alignItems: "center",
      }}>
        <span>Induction Planning Window: <strong>21:00 - 23:00 IST</strong></span>
        <span>Dawn Service: <strong>06:00 IST</strong></span>
        <span>Fleet: <strong>25 rakes</strong> (DepotA: Muttom | DepotB: Thiruvankulam)</span>
        <span style={{ marginLeft: "auto", color: kpiOk ? "#90ee90" : "#ff6b6b" }}>
          30-day KPI: <strong>{metrics.kpi_30day_avg}%</strong> (target {metrics.kpi_target}%)
        </span>
      </div>

      {/* KPI cards */}
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 16 }}>
        <Card label="Total Rakes"       value={metrics.total} />
        <Card label="In Service"        value={metrics.service}  type="SERVICE"
              sub={`A:${metrics.depot_a_service} B:${metrics.depot_b_service}`} />
        <Card label="Standby"           value={metrics.standby}  type="STANDBY" />
        <Card label="IBL (Inspection)"  value={metrics.ibl}      type="IBL" />
        <Card label="Conflict Alerts"   value={metrics.conflict_alerts}  type="ALERT" />
        <Card label="Must-Induct Blocked" value={metrics.must_induct_blocked} type="IBL" />
        <Card label="Shunting Hops"     value={metrics.total_shunting_hops} />
        <Card label="Fleet Avg Score"   value={metrics.avg_score} />
        <Card label="Punctuality KPI"
              value={`${metrics.kpi_30day_avg}%`}
              type={kpiOk ? "KPI_OK" : "KPI_BAD"}
              sub={`Target: ${metrics.kpi_target}%`} />
      </div>
    </div>
  );
}
