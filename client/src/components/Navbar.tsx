import { Link, useLocation } from 'react-router-dom';
import { Train, LayoutDashboard, Layers, GitBranch, ParkingSquare, Users, BarChart3 } from 'lucide-react';

const links = [
  { to: '/', label: 'Home', icon: Train },
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/layer1', label: 'Layer 1', icon: Layers },
  { to: '/layer2', label: 'Layer 2', icon: Layers },
  { to: '/whatif', label: 'What-If', icon: GitBranch },
  { to: '/trains', label: 'Trains', icon: Train },
  { to: '/parking', label: 'Parking', icon: ParkingSquare },
  { to: '/operators', label: 'Operators', icon: Users },
  { to: '/predictions', label: 'Predictions', icon: BarChart3 },
];

export default function Navbar() {
  const { pathname } = useLocation();

  return (
    <nav style={{
      background: 'rgba(15, 23, 42, 0.95)',
      borderBottom: '1px solid rgba(148, 163, 184, 0.15)',
      padding: '0.5rem 1.5rem',
      display: 'flex',
      alignItems: 'center',
      gap: '0.5rem',
      overflowX: 'auto',
      position: 'sticky',
      top: 0,
      zIndex: 50,
      backdropFilter: 'blur(12px)',
    }}>
      <span style={{
        fontWeight: 800,
        fontSize: '1.1rem',
        background: 'linear-gradient(135deg, #38bdf8, #06d6a0)',
        WebkitBackgroundClip: 'text',
        WebkitTextFillColor: 'transparent',
        marginRight: '1rem',
        whiteSpace: 'nowrap',
      }}>
        Kochi Metro Depot
      </span>

      {links.map(({ to, label, icon: Icon }) => {
        const active = pathname === to;
        return (
          <Link
            key={to}
            to={to}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '0.35rem',
              padding: '0.45rem 0.75rem',
              borderRadius: '8px',
              fontSize: '0.85rem',
              fontWeight: active ? 700 : 500,
              color: active ? '#06d6a0' : '#94a3b8',
              background: active ? 'rgba(6, 214, 160, 0.1)' : 'transparent',
              whiteSpace: 'nowrap',
              transition: 'all 0.2s',
            }}
          >
            <Icon size={16} />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
