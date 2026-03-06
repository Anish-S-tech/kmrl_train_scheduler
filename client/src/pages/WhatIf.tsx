import { useEffect, useState } from 'react';
import { getSwapScenarios, analyzeSwap } from '../services/api';
import { GitBranch, ArrowRightLeft, CheckCircle, XCircle, AlertTriangle } from 'lucide-react';

export default function WhatIf() {
  const [scenarios, setScenarios] = useState<any[]>([]);
  const [analysis, setAnalysis] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setLoading(true);
    getSwapScenarios()
      .then(({ data }) => setScenarios(data.scenarios || []))
      .catch(() => setError('Load Layer 1 results first'))
      .finally(() => setLoading(false));
  }, []);

  const handleAnalyze = async (sched: string, stand: string) => {
    setAnalyzing(true);
    setAnalysis(null);
    try {
      const { data } = await analyzeSwap(sched, stand);
      setAnalysis(data);
    } catch (e: any) {
      setError(e.response?.data?.error || 'Analysis failed');
    }
    setAnalyzing(false);
  };

  const recIcon = (rec: string) => {
    if (rec === 'ACCEPTED') return <CheckCircle size={18} style={{ color: '#06d6a0' }} />;
    if (rec === 'REJECTED') return <XCircle size={18} style={{ color: '#ef4444' }} />;
    return <AlertTriangle size={18} style={{ color: '#eab308' }} />;
  };

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <h2 style={{ fontSize: '1.5rem', fontWeight: 800, marginBottom: '1.5rem' }}>
        <GitBranch size={22} style={{ marginRight: '0.5rem', verticalAlign: 'text-bottom' }} />
        What-If Swap Analysis
      </h2>

      {error && <div style={{ background: 'rgba(239,68,68,0.15)', padding: '1rem', borderRadius: '10px', color: '#fca5a5', marginBottom: '1rem' }}>{error}</div>}

      <div className="grid-2">
        <div className="card" style={{ maxHeight: 500, overflowY: 'auto' }}>
          <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>Swap Scenarios ({scenarios.length})</h3>
          {loading && <p style={{ color: '#94a3b8' }}>Loading...</p>}
          {scenarios.map((s, i) => (
            <div key={i} style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: '0.6rem 0', borderBottom: '1px solid rgba(148,163,184,0.1)',
            }}>
              <div>
                <span style={{ fontFamily: 'monospace', fontWeight: 700 }}>{s.scheduled_train}</span>
                <ArrowRightLeft size={14} style={{ margin: '0 0.5rem', color: '#64748b' }} />
                <span style={{ fontFamily: 'monospace', fontWeight: 700 }}>{s.standby_train}</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                <span style={{ color: s.readiness_delta > 0 ? '#06d6a0' : s.readiness_delta < 0 ? '#ef4444' : '#94a3b8', fontWeight: 700 }}>
                  {s.readiness_delta > 0 ? '+' : ''}{s.readiness_delta}
                </span>
                <button className="btn btn-secondary" style={{ padding: '0.3rem 0.6rem', fontSize: '0.8rem' }}
                  onClick={() => handleAnalyze(s.scheduled_train, s.standby_train)} disabled={analyzing}>
                  Analyze
                </button>
              </div>
            </div>
          ))}
        </div>

        <div className="card">
          <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>Analysis Result</h3>
          {analyzing && <p style={{ color: '#94a3b8' }}>Analyzing...</p>}
          {analysis ? (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem' }}>
                {recIcon(analysis.recommendation)}
                <span style={{ fontWeight: 800, fontSize: '1.1rem' }}>{analysis.recommendation}</span>
              </div>
              <p style={{ color: '#94a3b8', marginBottom: '1rem' }}>{analysis.reason}</p>

              <div style={{ display: 'flex', gap: '1.5rem', marginBottom: '1rem' }}>
                <div>
                  <div style={{ fontSize: '0.8rem', color: '#64748b' }}>Scheduled</div>
                  <div style={{ fontWeight: 800, fontSize: '1.4rem' }}>{analysis.scheduled_train?.readiness}</div>
                </div>
                <div>
                  <div style={{ fontSize: '0.8rem', color: '#64748b' }}>Standby</div>
                  <div style={{ fontWeight: 800, fontSize: '1.4rem' }}>{analysis.standby_train?.readiness}</div>
                </div>
                <div>
                  <div style={{ fontSize: '0.8rem', color: '#64748b' }}>Delta</div>
                  <div style={{ fontWeight: 800, fontSize: '1.4rem', color: analysis.readiness_delta > 0 ? '#06d6a0' : '#ef4444' }}>
                    {analysis.readiness_delta > 0 ? '+' : ''}{analysis.readiness_delta}
                  </div>
                </div>
              </div>

              {analysis.risks?.length > 0 && (
                <div>
                  <h4 style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '0.5rem' }}>Risks</h4>
                  {analysis.risks.map((r: any, i: number) => (
                    <div key={i} style={{ padding: '0.4rem 0', fontSize: '0.85rem', color: r.severity === 'critical' ? '#fca5a5' : r.severity === 'high' ? '#fde047' : '#94a3b8' }}>
                      [{r.severity}] {r.detail}
                    </div>
                  ))}
                </div>
              )}

              <div style={{ marginTop: '1rem', fontSize: '0.85rem', color: '#64748b' }}>
                Extra shunting: {analysis.shunting_extra_moves} moves | Fuel: {analysis.estimated_fuel_litres}L
              </div>
            </div>
          ) : (
            <p style={{ color: '#64748b' }}>Select a scenario to analyze</p>
          )}
        </div>
      </div>
    </div>
  );
}
