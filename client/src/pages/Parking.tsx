import { useEffect, useState } from 'react';
import { getParkingBays, getParkingAssignments } from '../services/api';
import { ParkingSquare } from 'lucide-react';

export default function Parking() {
  const [bays, setBays] = useState<any[]>([]);
  const [assignments, setAssignments] = useState<any[]>([]);

  useEffect(() => {
    getParkingBays().then(({ data }) => setBays(data.bays || [])).catch(() => {});
    getParkingAssignments().then(({ data }) => setAssignments(data.assignments || [])).catch(() => {});
  }, []);

  const assignmentMap: Record<string, any[]> = {};
  for (const a of assignments) {
    if (!assignmentMap[a.bay]) assignmentMap[a.bay] = [];
    assignmentMap[a.bay].push(a);
  }

  const stablingBays = bays.filter(b => b.type === 'stabling');
  const maintenanceBays = bays.filter(b => b.type === 'maintenance');

  return (
    <div style={{ padding: '1.5rem 0' }}>
      <h2 style={{ fontSize: '1.5rem', fontWeight: 800, marginBottom: '1.5rem' }}>
        <ParkingSquare size={22} style={{ marginRight: '0.5rem', verticalAlign: 'text-bottom' }} />
        Parking Map
      </h2>

      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>Stabling Bays (PT01–PT12)</h3>
        <div className="grid-auto" style={{ gap: '0.75rem' }}>
          {stablingBays.map(bay => {
            const trains = assignmentMap[bay.bay] || [];
            return (
              <div key={bay.bay} style={{
                padding: '1rem',
                borderRadius: '12px',
                background: trains.length ? 'rgba(6,214,160,0.08)' : 'rgba(30,41,59,0.6)',
                border: `1px solid ${trains.length ? 'rgba(6,214,160,0.2)' : 'rgba(148,163,184,0.1)'}`,
              }}>
                <div style={{ fontWeight: 800, fontSize: '1rem', marginBottom: '0.5rem' }}>{bay.bay}</div>
                <div style={{ fontSize: '0.75rem', color: '#64748b', marginBottom: '0.5rem' }}>Capacity: {bay.capacity}</div>
                {trains.length > 0 ? (
                  trains.map((t: any) => (
                    <div key={t.train_id} style={{
                      background: 'rgba(6,214,160,0.15)',
                      padding: '0.35rem 0.6rem',
                      borderRadius: '6px',
                      fontFamily: 'monospace',
                      fontWeight: 700,
                      fontSize: '0.85rem',
                      color: '#6ee7b7',
                      marginBottom: '0.25rem',
                    }}>
                      {t.train_id} (pos {t.position})
                    </div>
                  ))
                ) : (
                  <div style={{ color: '#475569', fontSize: '0.8rem', fontStyle: 'italic' }}>Empty</div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      <div className="card">
        <h3 style={{ fontWeight: 700, marginBottom: '1rem' }}>IBL Maintenance Bays (IBL01–IBL05)</h3>
        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
          {maintenanceBays.map(bay => {
            const trains = assignmentMap[bay.bay] || [];
            return (
              <div key={bay.bay} style={{
                padding: '1rem',
                borderRadius: '12px',
                minWidth: 140,
                background: trains.length ? 'rgba(239,68,68,0.08)' : 'rgba(30,41,59,0.6)',
                border: `1px solid ${trains.length ? 'rgba(239,68,68,0.2)' : 'rgba(148,163,184,0.1)'}`,
              }}>
                <div style={{ fontWeight: 800, marginBottom: '0.25rem' }}>{bay.bay}</div>
                {trains.length > 0 ? (
                  trains.map((t: any) => (
                    <div key={t.train_id} style={{ fontFamily: 'monospace', fontWeight: 700, color: '#fca5a5', fontSize: '0.85rem' }}>
                      {t.train_id}
                    </div>
                  ))
                ) : (
                  <div style={{ color: '#475569', fontSize: '0.8rem', fontStyle: 'italic' }}>Available</div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
