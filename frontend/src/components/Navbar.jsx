import { useLocation } from 'react-router-dom';
import { MdSearch, MdNotifications, MdKeyboardArrowRight } from 'react-icons/md';
import { useAuth } from '../context/AuthContext';

const crumbs = {
  '/dashboard':  ['Home', 'Dashboard'],
  '/products':   ['Home', 'Products'],
  '/agent-chat': ['Home', 'Agent Chat'],
};

const Navbar = () => {
  const { pathname } = useLocation();
  const { user } = useAuth();
  const trail = crumbs[pathname] || ['Home'];
  const title = trail[trail.length - 1];
  const initials = user?.name
    ? user.name.split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase()
    : 'U';

  return (
    <header style={{
      height: 60, background: 'rgba(13,17,23,.9)',
      borderBottom: '1px solid #1e293b',
      backdropFilter: 'blur(12px)',
      display: 'flex', alignItems: 'center',
      justifyContent: 'space-between',
      padding: '0 24px', gap: 16,
      position: 'sticky', top: 0, zIndex: 40,
    }}>
      {/* Left: breadcrumb */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        {trail.map((crumb, i) => (
          <span key={i} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            {i > 0 && <MdKeyboardArrowRight style={{ color: '#334155', fontSize: 14 }} />}
            <span style={{
              fontSize: 13,
              color: i === trail.length - 1 ? '#e2e8f0' : '#475569',
              fontWeight: i === trail.length - 1 ? 600 : 400,
            }}>{crumb}</span>
          </span>
        ))}
      </div>

      {/* Right: search + actions + avatar */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        {/* Search */}
        <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
          <MdSearch style={{ position: 'absolute', left: 10, color: '#475569', fontSize: 16, pointerEvents: 'none' }} />
          <input
            placeholder="Search..."
            style={{
              background: '#0d1117', border: '1.5px solid #1e293b',
              color: '#e2e8f0', borderRadius: 10, padding: '7px 14px 7px 32px',
              fontSize: 13, outline: 'none', width: 180,
              transition: 'border-color .2s, width .3s',
            }}
            onFocus={e => { e.target.style.borderColor = '#6366f1'; e.target.style.width = '220px'; }}
            onBlur={e => { e.target.style.borderColor = '#1e293b'; e.target.style.width = '180px'; }}
          />
        </div>

        {/* Notifications */}
        <button className="btn-icon" style={{ position: 'relative' }}>
          <MdNotifications style={{ fontSize: 18 }} />
          <span style={{
            position: 'absolute', top: 5, right: 5,
            width: 7, height: 7, borderRadius: '50%',
            background: '#6366f1',
            boxShadow: '0 0 6px rgba(99,102,241,.8)',
          }} />
        </button>

        {/* Divider */}
        <div style={{ width: 1, height: 24, background: '#1e293b' }} />

        {/* User chip */}
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8,
          padding: '5px 10px', borderRadius: 10,
          background: 'rgba(30,41,59,.5)', border: '1px solid #1e293b',
          cursor: 'default',
        }}>
          <div style={{
            width: 28, height: 28, borderRadius: 8,
            background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            color: '#fff', fontSize: 11, fontWeight: 700, flexShrink: 0,
          }}>{initials}</div>
          <div style={{ lineHeight: 1.2 }}>
            <div style={{ color: '#e2e8f0', fontSize: 12.5, fontWeight: 600 }}>{user?.name?.split(' ')[0] || 'User'}</div>
            <div style={{ color: '#475569', fontSize: 10.5 }}>Admin</div>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Navbar;
