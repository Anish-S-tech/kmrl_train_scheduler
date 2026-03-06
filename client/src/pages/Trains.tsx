import { useEffect, useState } from 'react';
import { getTrains } from '../services/api';
import { Search, Train as TrainIcon } from 'lucide-react';

export default function Trains() {
  const [trains, setTrains] = useState<any[]>([]);
  const [filter, setFilter] = useState('');
  const [selected, setSelected] = useState<any>(null);

  useEffect(() => {
    getTrains().then(({ data }) => setTrains(data.trains || [])).catch(() => {});
  }, []);

  const filtered = trains.filter(t =>
    t.train_id.toLowerCase().includes(filter.toLowerCase()) ||
    t.status?.toLowerCase().includes(filter.toLowerCase())
  );

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800 }}>Fleet ({trains.length} trains)</h2>
        <div style={{ position: 'relative' }}>
          <Search size={16} style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)', color: '#64748b' }} />
          <input
            value={filter}
            onChange={e => setFilter(e.target.value)}
            placeholder="Search trains..."
            style={{
              padding: '0.5rem 0.75rem 0.5rem 2.25rem',
              background: 'rgba(30,41,59,0.6)',
              border: '1px solid rgba(148,163,184,0.2)',
              borderRadius: '8px',
              color: '#f8fafc',
              fontSize: '0.9rem',
              outline: 'none',
            }}
          />
        </div>
      </div>

      <div className="grid-2">
        <div style={{ maxHeight: 600, overflowY: 'auto' }}>
          {filtered.map(t => (
            <div
              key={t.train_id}
              className="card"
              style={{
                marginBottom: '0.75rem',
                cursor: 'pointer',
                borderColor: selected?.train_id === t.train_id ? 'rgba(6,214,160,0.5)' : undefined,
              }}
              onClick={() => setSelected(t)}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                  <TrainIcon size={18} style={{ color: '#38bdf8' }} />
                  <span style={{ fontFamily: 'monospace', fontWeight: 800 }}>{t.train_id}</span>
                </div>
                <span className={`badge ${t.status === 'in_service' || t.status === 'parking' ? 'badge-green' : t.status === 'standby' ? 'badge-yellow' : 'badge-red'}`}>
                  {t.status}
                </span>
              </div>
              <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: '#94a3b8' }}>
                Position: {t.current_position} | Jobs: {t.job_cards?.length || 0}
              </div>
            </div>
          ))}
        </div>

        <div className="card" style={{ position: 'sticky', top: '4rem', alignSelf: 'start' }}>
          {selected ? (
            <>
              <h3 style={{ fontWeight: 800, marginBottom: '1rem', fontFamily: 'monospace' }}>{selected.train_id}</h3>

              <Section title="Fitness Certificates">
                {Object.entries(selected.fitness_certificates || {}).map(([dept, cert]: any) => (
                  <div key={dept} style={{ display: 'flex', justifyContent: 'space-between', padding: '0.3rem 0', fontSize: '0.85rem' }}>
                    <span>{dept}</span>
                    <span className={`badge ${cert.status === 'valid' ? 'badge-green' : 'badge-red'}`}>{cert.status}</span>
                  </div>
                ))}
              </Section>

              <Section title="Mileage">
                {Object.entries(selected.current_mileage || {}).map(([comp, km]: any) => {
                  const limit = selected.maintenance_thresholds?.[comp] || 15000;
                  const pct = Math.round((km / limit) * 100);
                  return (
                    <div key={comp} style={{ marginBottom: '0.5rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', marginBottom: '0.2rem' }}>
                        <span>{comp}</span>
                        <span>{km.toLocaleString()} / {limit.toLocaleString()} km ({pct}%)</span>
                      </div>
                      <div style={{ height: 6, background: '#1e293b', borderRadius: 3, overflow: 'hidden' }}>
                        <div style={{ width: `${Math.min(pct, 100)}%`, height: '100%', background: pct > 90 ? '#ef4444' : pct > 70 ? '#eab308' : '#06d6a0', borderRadius: 3 }} />
                      </div>
                    </div>
                  );
                })}
              </Section>

              <Section title={`Job Cards (${selected.job_cards?.length || 0})`}>
                {(selected.job_cards || []).map((jc: any, i: number) => (
                  <div key={i} style={{ padding: '0.3rem 0', fontSize: '0.85rem', display: 'flex', justifyContent: 'space-between' }}>
                    <span>{jc.description}</span>
                    <span className={`badge ${jc.criticality === 'critical' ? 'badge-red' : jc.criticality === 'high' ? 'badge-yellow' : 'badge-blue'}`}>
                      {jc.criticality}
                    </span>
                  </div>
                ))}
              </Section>
            </>
          ) : (
            <p style={{ color: '#64748b' }}>Select a train to view details</p>
          )}
        </div>
      </div>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom: '1.25rem' }}>
      <h4 style={{ fontWeight: 600, fontSize: '0.9rem', color: '#94a3b8', marginBottom: '0.5rem' }}>{title}</h4>
      {children}
    </div>
  );
}
