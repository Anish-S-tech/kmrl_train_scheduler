import { useState } from 'react';
import { runOptimization, getOptimizationResults } from '../services/api';
import { Play, Download } from 'lucide-react';

export default function Layer1() {
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleRun = async () => {
    setLoading(true);
    setError('');
    try {
      const { data } = await runOptimization();
      setResult(data);
    } catch (e: any) {
      setError(e.response?.data?.error || 'Optimisation failed');
    }
    setLoading(false);
  };

  const handleLoad = async () => {
    try {
      const { data } = await getOptimizationResults();
      setResult(data);
    } catch {
      setError('No previous results found');
    }
  };

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800 }}>Layer 1 – Overnight Optimisation</h2>
        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <button className="btn btn-primary" onClick={handleRun} disabled={loading}>
            <Play size={16} /> {loading ? 'Running...' : 'Run Optimisation'}
          </button>
          <button className="btn btn-secondary" onClick={handleLoad}>
            <Download size={16} /> Load Latest
          </button>
        </div>
      </div>

      {error && <div style={{ background: 'rgba(239,68,68,0.15)', padding: '1rem', borderRadius: '10px', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}

      {result && (
        <>
          <div className="card" style={{ marginBottom: '1.5rem' }}>
            <p style={{ color: '#94a3b8' }}>{result.explanation}</p>
            <p style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '0.5rem' }}>
              Shunting moves: <strong style={{ color: '#f8fafc' }}>{result.total_shunting_moves}</strong>
            </p>
          </div>

          <div className="grid-2">
            <div className="card">
              <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>Readiness Scores</h3>
              <div style={{ maxHeight: 400, overflowY: 'auto' }}>
                {result.readiness_scores?.map((r: any) => (
                  <div key={r.train_id} style={{
                    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                    padding: '0.6rem 0', borderBottom: '1px solid rgba(148,163,184,0.1)',
                  }}>
                    <span style={{ fontFamily: 'monospace', fontWeight: 700 }}>{r.train_id}</span>
                    <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
                      <span className={`badge ${r.assigned_role === 'service' ? 'badge-green' : r.assigned_role === 'standby' ? 'badge-yellow' : 'badge-red'}`}>
                        {r.assigned_role}
                      </span>
                      <span style={{ fontWeight: 800, minWidth: 40, textAlign: 'right', color: r.score >= 70 ? '#06d6a0' : r.score >= 40 ? '#eab308' : '#ef4444' }}>
                        {r.score}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="card">
              <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>Cleaning Schedule</h3>
              <div style={{ maxHeight: 400, overflowY: 'auto' }}>
                {result.cleaning_assignments?.map((c: any, i: number) => (
                  <div key={i} style={{
                    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                    padding: '0.6rem 0', borderBottom: '1px solid rgba(148,163,184,0.1)',
                  }}>
                    <span style={{ fontFamily: 'monospace', fontWeight: 700 }}>{c.train_id}</span>
                    <span style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
                      Crew {c.crew} | {c.start}–{c.end} | {c.days_since_cleaning}d overdue
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
