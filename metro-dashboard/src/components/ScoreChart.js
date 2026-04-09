import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, Cell, ResponsiveContainer,
} from "recharts";

const COLOR = { SERVICE: "#28a745", STANDBY: "#ffc107", IBL: "#dc3545" };

export default function ScoreChart({ trains }) {
  if (!trains.length) return null;
  const data = [...trains].sort((a, b) => b.score - a.score);
  return (
    <div style={{ background: "#fff", borderRadius: 8, padding: 20,
                  boxShadow: "0 2px 8px rgba(0,0,0,0.08)", marginBottom: 28 }}>
      <h3 style={{ margin: "0 0 16px", fontSize: 15 }}>Train Scores (Phase 3 → Phase 5 adjusted)</h3>
      <ResponsiveContainer width="100%" height={240}>
        <BarChart data={data} margin={{ top: 4, right: 16, left: 0, bottom: 40 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="train_code" angle={-60} textAnchor="end" tick={{ fontSize: 10 }} />
          <YAxis tick={{ fontSize: 11 }} />
          <Tooltip formatter={(v) => v.toFixed(2)} />
          <ReferenceLine y={0} stroke="#333" strokeWidth={1.5} />
          <Bar dataKey="score" radius={[3, 3, 0, 0]}>
            {data.map((t, i) => (
              <Cell key={i} fill={COLOR[t.final_decision] || "#aaa"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
