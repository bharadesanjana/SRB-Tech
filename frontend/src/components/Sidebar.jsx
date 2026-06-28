import { NavLink, useNavigate } from 'react-router-dom';
import {
  MdDashboard, MdInventory2, MdSmartToy,
  MdLogout, MdBarChart,
} from 'react-icons/md';
import { RiRobot2Fill } from 'react-icons/ri';
import { useAuth } from '../context/AuthContext';

const navItems = [
  { to: '/dashboard',  icon: MdDashboard,  label: 'Dashboard',   color: '#6366f1' },
  { to: '/products',   icon: MdInventory2, label: 'Products',     color: '#10b981' },
  { to: '/agent-chat', icon: MdSmartToy,   label: 'Agent Chat',  color: '#8b5cf6' },
];

const Sidebar = () => {
  const { logout, user } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate('/'); };

  const initials = user?.name
    ? user.name.split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase()
    : 'U';

  return (
    <aside className="sidebar">
      {/* ── Logo ── */}
      <div style={{ padding: '20px 16px 16px', borderBottom: '1px solid #1e293b' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: 38, height: 38, borderRadius: 12,
            background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: '0 4px 14px rgba(99,102,241,.45)',
            flexShrink: 0,
          }}>
            <MdBarChart style={{ color: '#fff', fontSize: 20 }} />
          </div>
          <div>
            <div style={{ color: '#f8fafc', fontSize: 15, fontWeight: 700, lineHeight: 1.2 }}>SRB Tech</div>
            <div style={{ color: '#475569', fontSize: 11, fontWeight: 500, marginTop: 1 }}>Smart Retail</div>
          </div>
        </div>

        {/* Status pill */}
        <div style={{
          marginTop: 12, display: 'flex', alignItems: 'center', gap: 6,
          padding: '5px 10px', borderRadius: 99,
          background: 'rgba(16,185,129,.08)', border: '1px solid rgba(16,185,129,.15)',
          width: 'fit-content',
        }}>
          <span style={{
            width: 6, height: 6, borderRadius: '50%',
            background: '#10b981', display: 'block',
            boxShadow: '0 0 6px #10b981',
            animation: 'pulse 2s infinite',
          }} />
          <span style={{ color: '#10b981', fontSize: 11, fontWeight: 600 }}>All Systems Live</span>
        </div>
      </div>

      {/* ── Nav ── */}
      <nav style={{ flex: 1, padding: '16px 12px', display: 'flex', flexDirection: 'column', gap: 4 }}>
        <div style={{ fontSize: 10, fontWeight: 700, color: '#334155', textTransform: 'uppercase', letterSpacing: '.1em', padding: '0 8px', marginBottom: 8 }}>
          Navigation
        </div>

        {navItems.map(({ to, icon: Icon, label, color }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
          >
            <span className="nav-icon">
              <Icon />
            </span>
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* ── AI Agent Banner ── */}
      <div style={{ margin: '0 12px 12px', borderRadius: 12, padding: '12px', background: 'linear-gradient(135deg, rgba(99,102,241,.12), rgba(139,92,246,.08))', border: '1px solid rgba(99,102,241,.2)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{
            width: 30, height: 30, borderRadius: 8,
            background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
          }}>
            <RiRobot2Fill style={{ color: '#fff', fontSize: 15 }} />
          </div>
          <div>
            <div style={{ color: '#818cf8', fontSize: 11.5, fontWeight: 700 }}>AI Assistant</div>
            <div style={{ color: '#475569', fontSize: 10.5 }}>Retail Intelligence</div>
          </div>
        </div>
      </div>

      {/* ── User + Logout ── */}
      <div style={{ padding: '12px', borderTop: '1px solid #1e293b' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 10px', borderRadius: 10, background: 'rgba(30,41,59,.4)', marginBottom: 8 }}>
          <div style={{
            width: 32, height: 32, borderRadius: 9,
            background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            color: '#fff', fontSize: 12, fontWeight: 700, flexShrink: 0,
          }}>{initials}</div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ color: '#e2e8f0', fontSize: 12.5, fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {user?.name || 'User'}
            </div>
            <div style={{ color: '#475569', fontSize: 11, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {user?.email || ''}
            </div>
          </div>
        </div>

        <button
          onClick={handleLogout}
          className="btn btn-ghost"
          style={{ width: '100%', justifyContent: 'center', padding: '8px', fontSize: 12.5 }}
        >
          <MdLogout style={{ fontSize: 15 }} />
          Sign Out
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
