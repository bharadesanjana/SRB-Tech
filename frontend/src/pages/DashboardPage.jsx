import { useEffect, useState } from 'react';
import {
  MdInventory2, MdWarning, MdAttachMoney,
  MdTrendingUp, MdTrendingDown, MdAdd,
  MdShoppingCart, MdPerson, MdCheck, MdEdit,
  MdArrowForward, MdStorefront, MdAutoGraph,
} from 'react-icons/md';
import { RiRobot2Fill } from 'react-icons/ri';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useProducts } from '../hooks/useProducts';

/* ── KPI Card ───────────────────────────────────────── */
const KPICard = ({ title, value, sub, icon: Icon, trend, trendVal, accent, delay = 0, loading }) => {
  const colors = {
    indigo:  { bg: 'rgba(99,102,241,.12)',  icon: '#818cf8', glow: 'rgba(99,102,241,.3)',  grad: 'linear-gradient(135deg,#6366f1,#8b5cf6)' },
    amber:   { bg: 'rgba(245,158,11,.1)',   icon: '#fbbf24', glow: 'rgba(245,158,11,.25)', grad: 'linear-gradient(135deg,#f59e0b,#d97706)' },
    emerald: { bg: 'rgba(16,185,129,.1)',   icon: '#34d399', glow: 'rgba(16,185,129,.25)', grad: 'linear-gradient(135deg,#10b981,#059669)' },
  };
  const c = colors[accent] || colors.indigo;
  return (
    <div
      className={`kpi-card kpi-${accent} animate-fade-up`}
      style={{ animationDelay: `${delay}ms` }}
    >
      {/* Corner glow */}
      <div style={{
        position: 'absolute', top: -30, right: -30,
        width: 100, height: 100, borderRadius: '50%',
        background: c.glow, filter: 'blur(30px)',
        opacity: 0.5, pointerEvents: 'none',
      }} />

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16, position: 'relative' }}>
        <div>
          <p style={{ color: '#64748b', fontSize: 12, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.06em', marginBottom: 8 }}>
            {title}
          </p>
          {loading
            ? <div className="skeleton" style={{ height: 36, width: 100 }} />
            : <p style={{ color: '#f8fafc', fontSize: 32, fontWeight: 800, lineHeight: 1 }}>{value}</p>
          }
        </div>
        <div style={{
          width: 48, height: 48, borderRadius: 14,
          background: c.grad,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: `0 6px 20px ${c.glow}`,
          flexShrink: 0,
        }}>
          <Icon style={{ color: '#fff', fontSize: 22 }} />
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 6, position: 'relative' }}>
        <span style={{
          display: 'inline-flex', alignItems: 'center', gap: 3,
          fontSize: 12, fontWeight: 700,
          color: trend === 'up' ? '#34d399' : '#f87171',
        }}>
          {trend === 'up'
            ? <MdTrendingUp style={{ fontSize: 15 }} />
            : <MdTrendingDown style={{ fontSize: 15 }} />
          }
          {trendVal}
        </span>
        <span style={{ color: '#475569', fontSize: 12 }}>{sub}</span>
      </div>
    </div>
  );
};

/* ── Activity Item ──────────────────────────────────── */
const Activity = ({ icon: Icon, label, sub, time, color, bgColor, i }) => (
  <div
    className="animate-fade-up"
    style={{
      animationDelay: `${i * 60}ms`,
      display: 'flex', alignItems: 'center', gap: 12,
      padding: '10px 12px', borderRadius: 12,
      transition: 'background .15s',
      cursor: 'default',
    }}
    onMouseEnter={e => e.currentTarget.style.background = 'rgba(30,41,59,.5)'}
    onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
  >
    <div style={{
      width: 36, height: 36, borderRadius: 10, flexShrink: 0,
      background: bgColor,
      display: 'flex', alignItems: 'center', justifyContent: 'center',
    }}>
      <Icon style={{ color, fontSize: 17 }} />
    </div>
    <div style={{ flex: 1, minWidth: 0 }}>
      <p style={{ color: '#e2e8f0', fontSize: 13, fontWeight: 500, marginBottom: 2 }}>{label}</p>
      <p style={{ color: '#475569', fontSize: 12, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{sub}</p>
    </div>
    <span style={{ color: '#334155', fontSize: 11.5, flexShrink: 0 }}>{time}</span>
  </div>
);

/* ── Main ───────────────────────────────────────────── */
const DashboardPage = () => {
  const { user } = useAuth();
  const { stats, loading } = useProducts();
  const navigate = useNavigate();
  const [greeting, setGreeting] = useState('');

  useEffect(() => {
    const h = new Date().getHours();
    setGreeting(h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening');
  }, []);

  const formatCurrency = v =>
    new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(v);

  const kpis = [
    { title: 'Total Products', value: loading ? '—' : stats.total, sub: 'items tracked', icon: MdInventory2, trend: 'up', trendVal: '+12%', accent: 'indigo', delay: 0 },
    { title: 'Low Stock', value: loading ? '—' : stats.lowStock, sub: 'need restocking', icon: MdWarning, trend: stats.lowStock > 0 ? 'down' : 'up', trendVal: `${stats.lowStock} items`, accent: 'amber', delay: 80 },
    { title: 'Portfolio Value', value: loading ? '—' : formatCurrency(stats.totalValue), sub: 'total inventory', icon: MdAttachMoney, trend: 'up', trendVal: '+8.3%', accent: 'emerald', delay: 160 },
  ];

  const activities = [
    { icon: MdAdd, label: 'New product added', sub: 'Wireless Headphones — Electronics', time: '2m ago', color: '#818cf8', bgColor: 'rgba(99,102,241,.12)' },
    { icon: MdWarning, label: 'Low stock alert', sub: 'Running Shoes — Only 5 left', time: '15m ago', color: '#fbbf24', bgColor: 'rgba(245,158,11,.1)' },
    { icon: MdShoppingCart, label: 'Order fulfilled', sub: 'Order #ORD-1042 dispatched', time: '1h ago', color: '#34d399', bgColor: 'rgba(16,185,129,.1)' },
    { icon: MdPerson, label: 'New user registered', sub: 'john.doe@retailco.com', time: '2h ago', color: '#c084fc', bgColor: 'rgba(139,92,246,.12)' },
    { icon: MdEdit, label: 'Product updated', sub: 'Cotton T-Shirt — price changed', time: '3h ago', color: '#38bdf8', bgColor: 'rgba(56,189,248,.1)' },
    { icon: MdCheck, label: 'Inventory synced', sub: 'All records up to date', time: '5h ago', color: '#34d399', bgColor: 'rgba(16,185,129,.1)' },
  ];

  const categories = [
    { label: 'Electronics', pct: 72, color: '#6366f1' },
    { label: 'Clothing',    pct: 48, color: '#8b5cf6' },
    { label: 'Sports',      pct: 35, color: '#10b981' },
    { label: 'Accessories', pct: 26, color: '#f59e0b' },
  ];

  return (
    <div style={{ maxWidth: 1200, margin: '0 auto' }}>
      {/* ── Welcome banner ── */}
      <div
        className="animate-fade-up"
        style={{
          borderRadius: 20,
          background: 'linear-gradient(135deg, rgba(99,102,241,.15) 0%, rgba(139,92,246,.08) 50%, rgba(13,17,23,0) 100%)',
          border: '1px solid rgba(99,102,241,.2)',
          padding: '24px 28px', marginBottom: 24,
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          overflow: 'hidden', position: 'relative',
        }}
      >
        {/* BG decoration */}
        <div style={{
          position: 'absolute', right: -40, top: -40,
          width: 200, height: 200, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(99,102,241,.15) 0%, transparent 70%)',
          pointerEvents: 'none',
        }} />

        <div style={{ position: 'relative' }}>
          <p style={{ color: '#818cf8', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
            {greeting},
          </p>
          <h2 style={{ color: '#f8fafc', fontSize: 26, fontWeight: 800, marginBottom: 8 }}>
            {user?.name?.split(' ')[0] || 'Welcome'} 👋
          </h2>
          <p style={{ color: '#64748b', fontSize: 14 }}>
            Here's what's happening with your retail business today.
          </p>
          <div style={{ display: 'flex', gap: 10, marginTop: 16 }}>
            <button className="btn btn-primary" onClick={() => navigate('/products')} style={{ fontSize: 13, padding: '8px 16px' }}>
              <MdInventory2 style={{ fontSize: 15 }} /> Manage Products
            </button>
            <button className="btn btn-ghost" onClick={() => navigate('/agent-chat')} style={{ fontSize: 13, padding: '8px 16px' }}>
              <RiRobot2Fill style={{ fontSize: 15 }} /> Ask AI Agent
            </button>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 8, position: 'relative' }}>
          <div style={{
            width: 80, height: 80, borderRadius: 24,
            background: 'linear-gradient(135deg,rgba(99,102,241,.2),rgba(139,92,246,.2))',
            border: '1px solid rgba(99,102,241,.3)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            animation: 'floatUp 3s ease-in-out infinite',
          }}>
            <MdAutoGraph style={{ color: '#818cf8', fontSize: 36 }} />
          </div>
        </div>
      </div>

      {/* ── KPI Cards ── */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 24 }}>
        {kpis.map(k => <KPICard key={k.title} {...k} loading={loading} />)}
      </div>

      {/* ── Bottom grid ── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 380px', gap: 16 }}>
        {/* Recent Activity */}
        <div className="card animate-fade-up" style={{ animationDelay: '240ms' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
            <div>
              <h3 style={{ color: '#f8fafc', fontSize: 15, fontWeight: 700, marginBottom: 2 }}>Recent Activity</h3>
              <p style={{ color: '#475569', fontSize: 12 }}>Live updates from your store</p>
            </div>
            <button className="btn btn-ghost" style={{ fontSize: 12, padding: '6px 12px' }}>
              View all <MdArrowForward style={{ fontSize: 13 }} />
            </button>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {activities.map((a, i) => <Activity key={i} {...a} i={i} />)}
          </div>
        </div>

        {/* Right column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {/* Category breakdown */}
          <div className="card animate-fade-up" style={{ animationDelay: '300ms' }}>
            <h3 style={{ color: '#f8fafc', fontSize: 15, fontWeight: 700, marginBottom: 4 }}>Category Split</h3>
            <p style={{ color: '#475569', fontSize: 12, marginBottom: 20 }}>Inventory by department</p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {categories.map(({ label, pct, color }) => (
                <div key={label}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <span style={{ color: '#94a3b8', fontSize: 12.5 }}>{label}</span>
                    <span style={{ color: '#e2e8f0', fontSize: 12.5, fontWeight: 600 }}>{pct}%</span>
                  </div>
                  <div className="progress-bar">
                    <div
                      className="progress-fill"
                      style={{ width: `${pct}%`, background: `linear-gradient(90deg, ${color}, ${color}aa)` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* System health */}
          <div className="card animate-fade-up" style={{ animationDelay: '360ms', padding: 20 }}>
            <h3 style={{ color: '#f8fafc', fontSize: 15, fontWeight: 700, marginBottom: 16 }}>System Health</h3>
            {[
              { label: 'API Server', status: 'Operational', ok: true },
              { label: 'MongoDB', status: 'Connected', ok: true },
              { label: 'AI Agent', status: 'Active', ok: true },
              { label: 'Auth Service', status: 'Secured', ok: true },
            ].map(({ label, status, ok }) => (
              <div key={label} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0', borderBottom: '1px solid rgba(30,41,59,.5)' }}>
                <span style={{ color: '#64748b', fontSize: 12.5 }}>{label}</span>
                <span style={{ display: 'flex', alignItems: 'center', gap: 5, color: ok ? '#34d399' : '#f87171', fontSize: 12, fontWeight: 600 }}>
                  <span style={{ width: 6, height: 6, borderRadius: '50%', background: ok ? '#34d399' : '#f87171', animation: 'pulse 2s infinite' }} />
                  {status}
                </span>
              </div>
            ))}

            {/* AI agent CTA */}
            <button
              className="btn btn-primary"
              onClick={() => navigate('/agent-chat')}
              style={{ width: '100%', justifyContent: 'center', marginTop: 16, fontSize: 13, background: 'linear-gradient(135deg,#6366f1,#8b5cf6)' }}
            >
              <RiRobot2Fill /> Open AI Agent
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
