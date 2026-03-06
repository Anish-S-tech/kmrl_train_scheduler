import { useEffect, useState } from 'react';
import { getOptimizationResults, getScheduleResults, getTrains } from '../services/api';
import { Train, CheckCircle, AlertTriangle, XCircle } from 'lucide-react';

export default function Dashboard() {
  const [layer1, setLayer1] = useState<any>(null);
  const [layer2, setLayer2] = useState<any>(null);
  const [trainCount, setTrainCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.allSettled([
      getOptimizationResults(),
      getScheduleResults(),
      getTrains(),
    ]).then(([l1, l2, trains]) => {
      if (l1.status === 'fulfilled') setLayer1(l1.value.data);
      if (l2.status === 'fulfilled') setLayer2(l2.value.data);
      if (trains.status === 'fulfilled') setTrainCount(trains.value.data.count);
      setLoading(false);
    });
  }, []);

  if (loading) return <p style={{ padding: '2rem', color: '#94a3b8' }}>Loading dashboard...</p>;

  const service = layer1?.trains_to_service?.length ?? 0;
  const standby = layer1?.trains_to_standby?.length ?? 0;
  const ibl = layer1?.trains_to_ibl?.length ?? 0;
  const slots = layer2?.departure_schedule?.length ?? 0;

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <h2 style={{ fontSize: '1.5rem', fontWeight: 800, marginBottom: '1.5rem' }}>
        Operations Dashboard
      </h2>

      <div className="grid-3" style={{ marginBottom: '2rem' }}>
        <StatCard icon={<Train size={24} />} label="Total Fleet" value={trainCount} color="#38bdf8" />
        <StatCard icon={<CheckCircle size={24} />} label="In Service" value={service} color="#06d6a0" />
        <StatCard icon={<AlertTriangle size={24} />} label="Standby" value={standby} color="#eab308" />
        <StatCard icon={<XCircle size={24} />} label="In IBL" value={ibl} color="#ef4444" />
        <StatCard icon={<Train size={24} />} label="Departure Slots" value={slots} color="#a78bfa" />
        <StatCard icon={<Train size={24} />} label="Shunting Moves" value={layer1?.total_shunting_moves ?? '-'} color="#f97316" />
      </div>

      {layer1?.readiness_scores && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ marginBottom: '1rem', fontWeight: 700 }}>Readiness Scores</h3>
          <div className="grid-auto">
            {layer1.readiness_scores.slice(0, 12).map((r: any) => (
              <div key={r.train_id} style={{
                padding: '0.75rem',
                borderRadius: '10px',
                background: r.score >= 70 ? 'rgba(6,214,160,0.1)' : r.score >= 40 ? 'rgba(234,179,8,0.1)' : 'rgba(239,68,68,0.1)',
                border: `1px solid ${r.score >= 70 ? 'rgba(6,214,160,0.2)' : r.score >= 40 ? 'rgba(234,179,8,0.2)' : 'rgba(239,68,68,0.2)'}`,
              }}>
                <div style={{ fontWeight: 800, fontFamily: 'monospace', color: '#6ee7b7' }}>{r.train_id}</div>
                <div style={{ fontSize: '1.6rem', fontWeight: 900, color: r.score >= 70 ? '#06d6a0' : r.score >= 40 ? '#eab308' : '#ef4444' }}>
                  {r.score}
                </div>
                <span className={`badge ${r.assigned_role === 'service' ? 'badge-green' : r.assigned_role === 'standby' ? 'badge-yellow' : 'badge-red'}`}>
                  {r.assigned_role}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function StatCard({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: any; color: string }) {
  return (
    <div className="card" style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
      <div style={{ color }}>{icon}</div>
      <div>
        <div style={{ fontSize: '0.8rem', color: '#94a3b8', fontWeight: 500 }}>{label}</div>
        <div style={{ fontSize: '1.5rem', fontWeight: 800 }}>{value}</div>
      </div>
    </div>
  );
}
