import { useState } from 'react';
import { getDelayPredictions } from '../services/api';
import { BarChart3, Play } from 'lucide-react';

export default function Predictions() {
  const [predictions, setPredictions] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState<string | null>(null);

  const handleLoad = async () => {
    setLoading(true);
    setError('');
    try {
      const { data } = await getDelayPredictions();
      setPredictions(data.predictions || []);
    } catch (e: any) {
      setError(e.response?.data?.error || 'Failed to load predictions');
    }
    setLoading(false);
  };

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800 }}>
          <BarChart3 size={22} style={{ marginRight: '0.5rem', verticalAlign: 'text-bottom' }} />
          Delay Predictions
        </h2>
        <button className="btn btn-primary" onClick={handleLoad} disabled={loading}>
          <Play size={16} /> {loading ? 'Loading...' : 'Generate Predictions'}
        </button>
      </div>

      {error && <div style={{ background: 'rgba(239,68,68,0.15)', padding: '1rem', borderRadius: '10px', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}

      {predictions.length > 0 && (
        <div>
          {predictions.map((p) => {
            const key = `${p.train_id}-R${p.rotation}`;
            const isExpanded = expanded === key;
            const delayedEvents = p.events?.filter((e: any) => e.predicted_delay_min > 0) || [];

            return (
              <div key={key} className="card" style={{ marginBottom: '0.75rem' }}>
                <div
                  style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer' }}
                  onClick={() => setExpanded(isExpanded ? null : key)}
                >
                  <div>
                    <span style={{ fontFamily: 'monospace', fontWeight: 800, marginRight: '1rem' }}>{p.train_id}</span>
                    <span style={{ color: '#94a3b8', fontSize: '0.85rem' }}>Rotation {p.rotation}</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                    <span style={{
                      fontWeight: 700,
                      color: p.total_delay_min > 10 ? '#ef4444' : p.total_delay_min > 3 ? '#eab308' : '#06d6a0',
                    }}>
                      {p.total_delay_min.toFixed(1)} min total
                    </span>
                    <span className="badge badge-blue">{delayedEvents.length} delayed stops</span>
                    <span style={{ color: '#64748b' }}>{isExpanded ? '▲' : '▼'}</span>
                  </div>
                </div>

                {isExpanded && (
                  <div style={{ marginTop: '1rem', maxHeight: 350, overflowY: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                      <thead>
                        <tr style={{ borderBottom: '1px solid rgba(148,163,184,0.15)' }}>
                          <th style={th}>Station</th>
                          <th style={th}>Dir</th>
                          <th style={th}>Arrival</th>
                          <th style={th}>Delay</th>
                          <th style={th}>Cumulative</th>
                          <th style={th}>Causes</th>
                          <th style={th}>Weather</th>
                        </tr>
                      </thead>
                      <tbody>
                        {p.events?.map((ev: any, i: number) => (
                          <tr key={i} style={{
                            borderBottom: '1px solid rgba(148,163,184,0.06)',
                            background: ev.predicted_delay_min > 3 ? 'rgba(239,68,68,0.05)' : 'transparent',
                          }}>
                            <td style={td}>{ev.station}</td>
                            <td style={td}>{ev.direction}</td>
                            <td style={td}>{ev.arrival}</td>
                            <td style={{ ...td, fontWeight: 700, color: ev.predicted_delay_min > 0 ? '#ef4444' : '#06d6a0' }}>
                              {ev.predicted_delay_min > 0 ? `+${ev.predicted_delay_min.toFixed(1)}` : '0'}
                            </td>
                            <td style={td}>{ev.cumulative_delay_min?.toFixed(1) || '-'}</td>
                            <td style={{ ...td, fontSize: '0.75rem', color: '#94a3b8' }}>{ev.causes?.join(', ') || '-'}</td>
                            <td style={td}>{ev.weather?.type || '-'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

const th: React.CSSProperties = { textAlign: 'left', padding: '0.5rem', color: '#94a3b8', fontSize: '0.75rem', fontWeight: 600 };
const td: React.CSSProperties = { padding: '0.5rem', fontSize: '0.8rem' };
