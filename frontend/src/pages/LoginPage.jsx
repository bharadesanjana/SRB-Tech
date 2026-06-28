import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { MdEmail, MdLock, MdVisibility, MdVisibilityOff, MdArrowForward } from 'react-icons/md';
import { MdBarChart } from 'react-icons/md';
import { useAuth } from '../context/AuthContext';

const LoginPage = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [form, setForm] = useState({ email: '', password: '', remember: false });
  const [showPwd, setShowPwd] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = ({ target: { name, value, type, checked } }) => {
    setForm(p => ({ ...p, [name]: type === 'checkbox' ? checked : value }));
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.email || !form.password) { setError('Please fill in all fields.'); return; }
    setLoading(true);
    try {
      await login(form.email, form.password);
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid credentials. Please try again.');
    } finally { setLoading(false); }
  };

  return (
    <div style={{
      minHeight: '100vh', background: '#020617',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: '20px', position: 'relative', overflow: 'hidden',
    }}>
      {/* Ambient orbs */}
      <div style={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
        <div style={{
          position: 'absolute', width: 600, height: 600, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(99,102,241,.12) 0%, transparent 70%)',
          top: '-200px', right: '-100px',
        }} />
        <div style={{
          position: 'absolute', width: 500, height: 500, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(139,92,246,.08) 0%, transparent 70%)',
          bottom: '-150px', left: '-100px',
        }} />
        <div style={{
          position: 'absolute', width: 300, height: 300, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(6,182,212,.06) 0%, transparent 70%)',
          top: '40%', left: '30%',
        }} />
        {/* Dot grid */}
        <div style={{
          position: 'absolute', inset: 0,
          backgroundImage: 'radial-gradient(rgba(99,102,241,.08) 1px, transparent 1px)',
          backgroundSize: '28px 28px',
        }} />
      </div>

      {/* Card */}
      <div className="animate-fade-up" style={{ width: '100%', maxWidth: 420, position: 'relative' }}>
        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div style={{
            width: 56, height: 56, borderRadius: 18,
            background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
            display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: '0 8px 32px rgba(99,102,241,.4)',
            marginBottom: 16,
            animation: 'floatUp 3s ease-in-out infinite',
          }}>
            <MdBarChart style={{ color: '#fff', fontSize: 28 }} />
          </div>
          <h1 style={{ color: '#f8fafc', fontSize: 24, fontWeight: 800, marginBottom: 6 }}>
            Welcome back
          </h1>
          <p style={{ color: '#475569', fontSize: 14 }}>Sign in to SRB Tech Platform</p>
        </div>

        {/* Form card */}
        <div style={{
          background: 'rgba(15,23,42,.8)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255,255,255,.06)',
          borderRadius: 20, padding: 32,
          boxShadow: '0 24px 64px rgba(0,0,0,.5)',
        }}>
          {/* Error */}
          {error && (
            <div className="animate-scale-in" style={{
              background: 'rgba(239,68,68,.1)', border: '1px solid rgba(239,68,68,.25)',
              borderRadius: 10, padding: '10px 14px',
              display: 'flex', alignItems: 'center', gap: 8, marginBottom: 20,
            }}>
              <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#f87171', flexShrink: 0 }} />
              <span style={{ color: '#f87171', fontSize: 13 }}>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit}>
            {/* Email */}
            <div style={{ marginBottom: 16 }}>
              <label className="label">Email</label>
              <div style={{ position: 'relative' }}>
                <MdEmail style={{
                  position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)',
                  color: '#475569', fontSize: 17, pointerEvents: 'none',
                }} />
                <input
                  id="login-email"
                  name="email" type="email"
                  value={form.email} onChange={handleChange}
                  className="input" placeholder="you@company.com"
                  style={{ paddingLeft: 38 }}
                  autoComplete="email"
                />
              </div>
            </div>

            {/* Password */}
            <div style={{ marginBottom: 16 }}>
              <label className="label">Password</label>
              <div style={{ position: 'relative' }}>
                <MdLock style={{
                  position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)',
                  color: '#475569', fontSize: 17, pointerEvents: 'none',
                }} />
                <input
                  id="login-password"
                  name="password" type={showPwd ? 'text' : 'password'}
                  value={form.password} onChange={handleChange}
                  className="input" placeholder="••••••••"
                  style={{ paddingLeft: 38, paddingRight: 38 }}
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPwd(!showPwd)}
                  style={{
                    position: 'absolute', right: 10, top: '50%', transform: 'translateY(-50%)',
                    background: 'none', border: 'none', cursor: 'pointer',
                    color: '#475569', fontSize: 17, display: 'flex', alignItems: 'center',
                    transition: 'color .15s',
                  }}
                  onMouseEnter={e => e.currentTarget.style.color = '#818cf8'}
                  onMouseLeave={e => e.currentTarget.style.color = '#475569'}
                >
                  {showPwd ? <MdVisibilityOff /> : <MdVisibility />}
                </button>
              </div>
            </div>

            {/* Options */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
                <div
                  onClick={() => setForm(p => ({ ...p, remember: !p.remember }))}
                  style={{
                    width: 16, height: 16, borderRadius: 5,
                    border: `1.5px solid ${form.remember ? '#6366f1' : '#334155'}`,
                    background: form.remember ? '#6366f1' : 'transparent',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    transition: 'all .15s', cursor: 'pointer',
                  }}
                >
                  {form.remember && (
                    <svg width="9" height="9" viewBox="0 0 12 12" fill="white">
                      <path d="M10.28 2.28L3.989 8.575 1.695 6.28A1 1 0 00.28 7.695l3 3a1 1 0 001.414 0l7-7A1 1 0 0010.28 2.28z"/>
                    </svg>
                  )}
                </div>
                <span style={{ color: '#64748b', fontSize: 13 }}>Remember me</span>
              </label>
              <button type="button" style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#818cf8', fontSize: 13, fontWeight: 500 }}>
                Forgot password?
              </button>
            </div>

            {/* Submit */}
            <button
              id="login-submit"
              type="submit"
              disabled={loading}
              className="btn btn-primary"
              style={{ width: '100%', justifyContent: 'center', padding: '12px', fontSize: 14, borderRadius: 12 }}
            >
              {loading ? (
                <>
                  <span style={{ width: 16, height: 16, border: '2px solid rgba(255,255,255,.3)', borderTopColor: '#fff', borderRadius: '50%' }} className="animate-spin" />
                  Signing in...
                </>
              ) : (
                <>Sign in <MdArrowForward style={{ fontSize: 16 }} /></>
              )}
            </button>
          </form>

          {/* Divider */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, margin: '24px 0 18px' }}>
            <div style={{ flex: 1, height: 1, background: '#1e293b' }} />
            <span style={{ color: '#334155', fontSize: 11, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.08em' }}>Demo</span>
            <div style={{ flex: 1, height: 1, background: '#1e293b' }} />
          </div>

          {/* Demo credentials */}
          <button
            type="button"
            onClick={() => setForm({ email: 'admin@srbtech.com', password: 'admin123', remember: false })}
            style={{
              width: '100%', background: 'rgba(99,102,241,.07)',
              border: '1px dashed rgba(99,102,241,.3)', borderRadius: 10,
              padding: '10px 14px', cursor: 'pointer', transition: 'all .18s',
              textAlign: 'left',
            }}
            onMouseEnter={e => e.currentTarget.style.background = 'rgba(99,102,241,.13)'}
            onMouseLeave={e => e.currentTarget.style.background = 'rgba(99,102,241,.07)'}
          >
            <div style={{ color: '#818cf8', fontSize: 11.5, fontWeight: 700, marginBottom: 4 }}>CLICK TO USE DEMO ACCOUNT</div>
            <div style={{ color: '#64748b', fontSize: 12 }}>admin@srbtech.com · admin123</div>
          </button>
        </div>

        <p style={{ textAlign: 'center', color: '#334155', fontSize: 12, marginTop: 24 }}>
          © 2024 SRB Tech · Smart Retail Business Technology
        </p>
      </div>
    </div>
  );
};

export default LoginPage;
