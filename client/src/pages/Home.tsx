import { useNavigate } from 'react-router-dom';
import { Train, Layers, GitBranch, ParkingSquare, Users, BarChart3, Database } from 'lucide-react';
import { seedData } from '../services/api';
import { useState } from 'react';

const features = [
  { icon: Layers, title: 'Layer 1 – Overnight Optimisation', desc: 'Readiness scoring, train assignment (service / standby / IBL), cleaning schedule, parking.', link: '/layer1' },
  { icon: Layers, title: 'Layer 2 – Departure Scheduling', desc: 'Assign trains to departure slots, holiday-aware timetable, shunting minimisation.', link: '/layer2' },
  { icon: GitBranch, title: 'What-If Analysis', desc: 'Swap impact analysis between scheduled and standby trains.', link: '/whatif' },
  { icon: Train, title: 'Fleet Management', desc: 'View all trains, fitness certificates, job cards, mileage, branding contracts.', link: '/trains' },
  { icon: ParkingSquare, title: 'Parking Management', desc: 'Visual bay assignments, collision detection, position tracking.', link: '/parking' },
  { icon: Users, title: 'Operator Duties', desc: 'Shift management, duty assignment, leave handling, trip schedules.', link: '/operators' },
  { icon: BarChart3, title: 'Delay Predictions', desc: 'Weather-aware, mileage-based delay forecasting across all stations.', link: '/predictions' },
];

export default function Home() {
  const navigate = useNavigate();
  const [seeding, setSeeding] = useState(false);
  const [seeded, setSeeded] = useState(false);

  const handleSeed = async () => {
    setSeeding(true);
    try {
      await seedData();
      setSeeded(true);
    } catch (e) {
      alert('Failed to seed data. Is the backend running?');
    }
    setSeeding(false);
  };

  return (
    <div style={{ padding: '2rem 0' }}>
      <div style={{ textAlign: 'center', marginBottom: '3rem' }}>
        <h1 style={{
          fontSize: '3rem',
          fontWeight: 900,
          background: 'linear-gradient(135deg, #38bdf8, #06d6a0)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          marginBottom: '0.75rem',
        }}>
          Kochi Metro Depot Management
        </h1>
        <p style={{ color: '#94a3b8', fontSize: '1.15rem', maxWidth: 600, margin: '0 auto' }}>
          Intelligent train scheduling, readiness optimisation, and depot operations
          for Kochi Metro Rail (KMRL).
        </p>

        <div style={{ marginTop: '1.5rem', display: 'flex', gap: '1rem', justifyContent: 'center' }}>
          <button className="btn btn-primary" onClick={() => navigate('/dashboard')}>
            <BarChart3 size={18} /> Open Dashboard
          </button>
          <button
            className="btn btn-secondary"
            onClick={handleSeed}
            disabled={seeding || seeded}
          >
            <Database size={18} />
            {seeded ? 'Data Seeded' : seeding ? 'Seeding...' : 'Seed Sample Data'}
          </button>
        </div>
      </div>

      <div className="grid-auto" style={{ gap: '1.5rem' }}>
        {features.map(({ icon: Icon, title, desc, link }) => (
          <div
            key={link}
            className="card"
            style={{ cursor: 'pointer', transition: 'transform 0.2s' }}
            onClick={() => navigate(link)}
            onMouseEnter={e => (e.currentTarget.style.transform = 'translateY(-4px)')}
            onMouseLeave={e => (e.currentTarget.style.transform = 'none')}
          >
            <Icon size={28} style={{ color: '#06d6a0', marginBottom: '0.75rem' }} />
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '0.5rem' }}>{title}</h3>
            <p style={{ fontSize: '0.875rem', color: '#94a3b8', lineHeight: 1.5 }}>{desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
