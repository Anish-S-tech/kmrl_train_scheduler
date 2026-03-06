import { useState } from 'react';
import { runSchedule, getScheduleResults } from '../services/api';
import { Play, Download, Clock } from 'lucide-react';

export default function Layer2() {
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleRun = async () => {
    setLoading(true);
    setError('');
    try {
      const { data } = await runSchedule();
      setResult(data);
    } catch (e: any) {
      setError(e.response?.data?.error || 'Scheduling failed');
    }
    setLoading(false);
  };

  const handleLoad = async () => {
    try {
      const { data } = await getScheduleResults();
      setResult(data);
    } catch {
      setError('No previous schedule found');
    }
  };

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800 }}>Layer 2 – Departure Scheduling</h2>
        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <button className="btn btn-primary" onClick={handleRun} disabled={loading}>
            <Play size={16} /> {loading ? 'Running...' : 'Run Schedule'}
          </button>
          <button className="btn btn-secondary" onClick={handleLoad}>
            <Download size={16} /> Load Latest
          </button>
        </div>
      </div>

      {error && <div style={{ background: 'rgba(239,68,68,0.15)', padding: '1rem', borderRadius: '10px', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}

      {result && (
        <>
          {result.timetable_info && (
            <div className="card" style={{ marginBottom: '1.5rem' }}>
              <h3 style={{ fontWeight: 700, marginBottom: '0.75rem' }}>Timetable</h3>
              <div style={{ display: 'flex', gap: '2rem', color: '#94a3b8', fontSize: '0.9rem' }}>
                <span>Type: <strong style={{ color: '#f8fafc' }}>{result.timetable_info.service_type}</strong></span>
                <span>First: <strong style={{ color: '#f8fafc' }}>{result.timetable_info.first_service}</strong></span>
                <span>Last: <strong style={{ color: '#f8fafc' }}>{result.timetable_info.last_service}</strong></span>
                <span>Peak headway: <strong style={{ color: '#f8fafc' }}>{result.timetable_info.peak_headway} min</strong></span>
              </div>
            </div>
          )}

          <div className="card">
            <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>Departure Schedule</h3>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid rgba(148,163,184,0.2)' }}>
                    <th style={th}>Slot</th>
                    <th style={th}>Train</th>
                    <th style={th}>Departure</th>
                    <th style={th}>Readiness</th>
                    <th style={th}>Track</th>
                    <th style={th}>Position</th>
                  </tr>
                </thead>
                <tbody>
                  {result.departure_schedule?.map((d: any) => (
                    <tr key={d.slot} style={{ borderBottom: '1px solid rgba(148,163,184,0.08)' }}>
                      <td style={td}>{d.slot}</td>
                      <td style={{ ...td, fontFamily: 'monospace', fontWeight: 700 }}>{d.train_id}</td>
                      <td style={td}>
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}>
                          <Clock size={14} style={{ color: '#38bdf8' }} /> {d.departure_time}
                        </span>
                      </td>
                      <td style={td}>
                        <span style={{ fontWeight: 800, color: d.readiness >= 70 ? '#06d6a0' : d.readiness >= 40 ? '#eab308' : '#ef4444' }}>
                          {d.readiness}
                        </span>
                      </td>
                      <td style={td}>{d.parking?.track_id || '-'}</td>
                      <td style={td}>{d.parking?.position || '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

const th: React.CSSProperties = { textAlign: 'left', padding: '0.75rem 0.5rem', color: '#94a3b8', fontSize: '0.8rem', fontWeight: 600 };
const td: React.CSSProperties = { padding: '0.75rem 0.5rem', fontSize: '0.9rem' };
