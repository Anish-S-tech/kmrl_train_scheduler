import { useEffect, useState } from 'react';
import { getOperators, getOperatorDuty, markLeave } from '../services/api';
import { Users, Calendar, LogOut } from 'lucide-react';

export default function Operators() {
  const [operators, setOperators] = useState<any[]>([]);
  const [filter, setFilter] = useState('');
  const [duty, setDuty] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getOperators()
      .then(({ data }) => setOperators(data.operators || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const filtered = operators.filter(o =>
    o.operator_id.toLowerCase().includes(filter.toLowerCase()) ||
    o.name.toLowerCase().includes(filter.toLowerCase()) ||
    o.shift.toLowerCase().includes(filter.toLowerCase())
  );

  const viewDuty = async (id: string) => {
    try {
      const { data } = await getOperatorDuty(id);
      setDuty(data);
    } catch {
      setDuty({ message: 'No duty found' });
    }
  };

  const handleLeave = async (id: string) => {
    try {
      const { data } = await markLeave(id);
      alert(data.message);
      // Refresh
      const { data: ops } = await getOperators();
      setOperators(ops.operators || []);
    } catch {
      alert('Failed to mark leave');
    }
  };

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h2 style={{ fontSize: '1.5rem', fontWeight: 800 }}>
          <Users size={22} style={{ marginRight: '0.5rem', verticalAlign: 'text-bottom' }} />
          Operators ({operators.length})
        </h2>
        <input
          value={filter}
          onChange={e => setFilter(e.target.value)}
          placeholder="Search operators..."
          style={{
            padding: '0.5rem 0.75rem',
            background: 'rgba(30,41,59,0.6)',
            border: '1px solid rgba(148,163,184,0.2)',
            borderRadius: '8px',
            color: '#f8fafc',
            fontSize: '0.9rem',
            outline: 'none',
          }}
        />
      </div>

      <div className="grid-2">
        <div style={{ maxHeight: 600, overflowY: 'auto' }}>
          {loading && <p style={{ color: '#94a3b8' }}>Loading...</p>}
          {filtered.map(op => (
            <div key={op.operator_id} className="card" style={{ marginBottom: '0.75rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontWeight: 700 }}>{op.name}</div>
                  <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                    {op.operator_id} | {op.shift} shift
                    {op.is_spare && ' | Spare'}
                    {op.is_on_leave && ' | On Leave'}
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button className="btn btn-secondary" style={{ padding: '0.3rem 0.5rem', fontSize: '0.8rem' }}
                    onClick={() => viewDuty(op.operator_id)}>
                    <Calendar size={14} /> Duty
                  </button>
                  {!op.is_on_leave && (
                    <button className="btn btn-danger" style={{ padding: '0.3rem 0.5rem', fontSize: '0.8rem' }}
                      onClick={() => handleLeave(op.operator_id)}>
                      <LogOut size={14} /> Leave
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="card" style={{ position: 'sticky', top: '4rem', alignSelf: 'start' }}>
          <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>Duty Details</h3>
          {duty ? (
            duty.message ? <p style={{ color: '#94a3b8' }}>{duty.message}</p> : (
              <div>
                <p style={{ fontWeight: 700, marginBottom: '0.5rem' }}>{duty.operator_name} ({duty.operator_id})</p>
                <p style={{ fontSize: '0.85rem', color: '#94a3b8', marginBottom: '1rem' }}>
                  Train: <strong style={{ color: '#f8fafc' }}>{duty.train_id}</strong> |
                  Departure: <strong style={{ color: '#f8fafc' }}>{duty.departure_time}</strong> |
                  Shift: {duty.shift}
                </p>

                <h4 style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '0.5rem' }}>Trip Schedule</h4>
                <div style={{ maxHeight: 250, overflowY: 'auto' }}>
                  {duty.trips?.map((trip: any, i: number) => (
                    <div key={i} style={{ padding: '0.35rem 0', fontSize: '0.8rem', borderBottom: '1px solid rgba(148,163,184,0.08)' }}>
                      R{trip.rotation} {trip.direction} | {trip.from} → {trip.to} | {trip.depart}–{trip.arrive}
                    </div>
                  ))}
                </div>

                <h4 style={{ fontWeight: 600, fontSize: '0.9rem', marginTop: '1rem', marginBottom: '0.5rem' }}>Pre-Departure Checklist</h4>
                {duty.checklist?.map((item: string, i: number) => (
                  <div key={i} style={{ fontSize: '0.8rem', color: '#94a3b8', padding: '0.2rem 0' }}>
                    ☐ {item}
                  </div>
                ))}
              </div>
            )
          ) : (
            <p style={{ color: '#64748b' }}>Select an operator to view duty</p>
          )}
        </div>
      </div>
    </div>
  );
}
