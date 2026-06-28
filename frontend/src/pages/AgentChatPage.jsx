import { useState, useRef, useEffect, useCallback } from 'react';
import {
  MdSend, MdAdd, MdDelete, MdContentCopy, MdDone, MdPerson,
  MdInventory2, MdCampaign, MdAutoAwesome, MdStorefront, MdHistory,
  MdChevronLeft, MdChevronRight, MdDeleteSweep,
} from 'react-icons/md';
import { RiRobot2Fill } from 'react-icons/ri';
import agentService, {
  getSessionId, startNewSession, activateSession,
} from '../services/agentService';

// ── Helpers ───────────────────────────────────────────────────────────────────────
const fmt = d => new Date(d).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
const fmtDate = d => {
  const dt = new Date(d);
  const now = new Date();
  const diff = now - dt;
  if (diff < 60000) return 'just now';
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
  return dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
};

// Maps agent_key → display config
const AGENT_META = {
  inventory : { label: 'Inventory',  icon: MdInventory2,  color: '#06b6d4', bg: 'rgba(6,182,212,.12)'  },
  marketing : { label: 'Marketing',  icon: MdCampaign,    color: '#f59e0b', bg: 'rgba(245,158,11,.12)' },
  product   : { label: 'Product',    icon: MdAutoAwesome, color: '#8b5cf6', bg: 'rgba(139,92,246,.12)' },
  retail    : { label: 'Retail',     icon: MdStorefront,  color: '#10b981', bg: 'rgba(16,185,129,.12)' },
};

const ROUTING_COLORS = {
  gemini         : { color: '#818cf8', label: '✦ Gemini' },
  keyword        : { color: '#64748b', label: '⌗ Keyword' },
  default        : { color: '#475569', label: '→ Default' },
  error_fallback : { color: '#f87171', label: '⚠ Fallback' },
};

const prompts = [
  { text: 'Show me low stock products',                        emoji: '⚠️' },
  { text: 'Give me an inventory summary',                      emoji: '📦' },
  { text: 'Write an Instagram caption for wireless earbuds',   emoji: '📸' },
  { text: 'Improve title: Blue Cotton Kurta Men Slim Fit',     emoji: '🏷️' },
  { text: 'Suggest SEO tags for genuine leather wallet',       emoji: '🔍' },
  { text: 'Business performance report',                       emoji: '📊' },
];

// ── Typing dots ───────────────────────────────────────────────────────────────────
const TypingDots = () => (
  <div style={{ display: 'flex', gap: 4, padding: '4px 0', alignItems: 'center' }}>
    {[0, 1, 2].map(i => (
      <span key={i} style={{
        width: 7, height: 7, borderRadius: '50%', background: '#6366f1',
        display: 'block', animation: 'bounce 1.4s infinite ease-in-out',
        animationDelay: `${i * 0.16}s`,
      }} />
    ))}
  </div>
);

// ── Agent badge (per message) ─────────────────────────────────────────────────────
const AgentBadge = ({ agentKey, routingMethod, durationMs }) => {
  const meta  = AGENT_META[agentKey]  || AGENT_META.retail;
  const route = ROUTING_COLORS[routingMethod] || ROUTING_COLORS.keyword;
  const Icon  = meta.icon;
  return (
    <div style={{
      display: 'inline-flex', alignItems: 'center', gap: 5,
      padding: '3px 9px 3px 6px',
      background: meta.bg, border: `1px solid ${meta.color}22`,
      borderRadius: 99, marginBottom: 3,
    }}>
      <Icon style={{ color: meta.color, fontSize: 11 }} />
      <span style={{ color: meta.color, fontSize: 10.5, fontWeight: 700 }}>{meta.label}</span>
      <span style={{ color: '#1e293b', fontSize: 9 }}>·</span>
      <span style={{ color: route.color, fontSize: 10, fontWeight: 600 }}>{route.label}</span>
      {durationMs > 0 && <>
        <span style={{ color: '#1e293b', fontSize: 9 }}>·</span>
        <span style={{ color: '#334155', fontSize: 10 }}>{durationMs}ms</span>
      </>}
    </div>
  );
};

// ── Message bubble ────────────────────────────────────────────────────────────────
const Bubble = ({ msg }) => {
  const [copied, setCopied] = useState(false);
  const isUser = msg.role === 'user';
  const copy = () => { navigator.clipboard.writeText(msg.content); setCopied(true); setTimeout(() => setCopied(false), 2000); };

  return (
    <div className="animate-fade-up" style={{ display: 'flex', flexDirection: isUser ? 'row-reverse' : 'row', gap: 10, alignItems: 'flex-end', maxWidth: '100%' }}>
      <div style={{
        width: 32, height: 32, borderRadius: 10, flexShrink: 0,
        background: isUser ? 'linear-gradient(135deg,#6366f1,#4f46e5)' : 'linear-gradient(135deg,#8b5cf6,#6366f1)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        boxShadow: isUser ? '0 4px 12px rgba(99,102,241,.35)' : '0 4px 12px rgba(139,92,246,.35)',
        marginBottom: (!isUser && msg.meta) ? 28 : 20,
      }}>
        {isUser ? <MdPerson style={{ color: '#fff', fontSize: 17 }} /> : <RiRobot2Fill style={{ color: '#fff', fontSize: 15 }} />}
      </div>

      <div style={{ maxWidth: '72%', display: 'flex', flexDirection: 'column', alignItems: isUser ? 'flex-end' : 'flex-start', gap: 4 }}>
        {!isUser && msg.meta && !msg.loading && (
          <AgentBadge agentKey={msg.meta.agent_key} routingMethod={msg.meta.routing_method} durationMs={msg.meta.duration_ms} />
        )}
        <div style={{
          padding: '11px 16px',
          borderRadius: isUser ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
          background: isUser ? 'linear-gradient(135deg,#6366f1,#4f46e5)' : '#0f172a',
          border: isUser ? 'none' : '1px solid #1e293b',
          color: isUser ? '#fff' : '#e2e8f0',
          fontSize: 13.5, lineHeight: 1.65,
          boxShadow: isUser ? '0 4px 20px rgba(99,102,241,.25)' : '0 2px 8px rgba(0,0,0,.3)',
        }}>
          {msg.loading ? <TypingDots /> : <p style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{msg.content}</p>}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexDirection: isUser ? 'row-reverse' : 'row', padding: '0 4px' }}>
          <span style={{ color: '#334155', fontSize: 11 }}>{fmt(msg.timestamp)}</span>
          {!isUser && !msg.loading && (
            <button onClick={copy} style={{ background: 'none', border: 'none', cursor: 'pointer', color: copied ? '#34d399' : '#334155', fontSize: 12, display: 'flex', alignItems: 'center', transition: 'color .15s' }}>
              {copied ? <MdDone /> : <MdContentCopy />}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

// ── Sidebar conversation item ─────────────────────────────────────────────────────
const ConvoItem = ({ c, isActive, onClick, onDelete }) => {
  const meta = AGENT_META[c.agent_key] || AGENT_META.retail;
  const Icon = meta.icon;
  return (
    <div
      onClick={onClick}
      style={{
        display: 'flex', alignItems: 'center', gap: 8,
        padding: '9px 10px', borderRadius: 10, cursor: 'pointer',
        background : isActive ? 'rgba(99,102,241,.12)' : 'transparent',
        border     : `1px solid ${isActive ? 'rgba(99,102,241,.2)' : 'transparent'}`,
        transition : 'all .15s', position: 'relative',
      }}
      onMouseEnter={e => { if (!isActive) e.currentTarget.style.background = 'rgba(30,41,59,.5)'; e.currentTarget.querySelector('.del-btn').style.opacity = 1; }}
      onMouseLeave={e => { if (!isActive) e.currentTarget.style.background = 'transparent'; e.currentTarget.querySelector('.del-btn').style.opacity = 0; }}
    >
      <Icon style={{ color: isActive ? meta.color : '#334155', fontSize: 13, flexShrink: 0 }} />
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ fontSize: 12.5, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: isActive ? '#c7d2fe' : '#64748b', fontWeight: isActive ? 600 : 400 }}>
          {c.title || 'Untitled'}
        </div>
        <div style={{ fontSize: 10, color: '#334155', marginTop: 1 }}>{fmtDate(c.updated_at)} · {c.turn_count} turns</div>
      </div>
      <button
        className="del-btn"
        onClick={e => { e.stopPropagation(); onDelete(c.session_id); }}
        style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#475569', fontSize: 13, opacity: 0, transition: 'opacity .15s, color .15s', display: 'flex', alignItems: 'center', padding: 2, borderRadius: 4, flexShrink: 0 }}
        onMouseEnter={e => { e.currentTarget.style.color = '#f87171'; }}
        onMouseLeave={e => { e.currentTarget.style.color = '#475569'; }}
      >
        <MdDelete />
      </button>
    </div>
  );
};

// ── Main ──────────────────────────────────────────────────────────────────────────
const AgentChatPage = () => {
  const [messages,   setMessages]   = useState([]);       // current session turns
  const [convos,     setConvos]     = useState([]);       // sidebar list
  const [activeId,   setActiveId]   = useState(() => getSessionId());
  const [input,      setInput]      = useState('');
  const [sending,    setSending]    = useState(false);
  const [loading,    setLoading]    = useState(true);     // initial history load
  const [lastAgent,  setLastAgent]  = useState(null);
  const [histPage,   setHistPage]   = useState(1);
  const [hasMore,    setHasMore]    = useState(false);
  const [loadingMore,setLoadingMore]= useState(false);

  const endRef   = useRef(null);
  const inputRef = useRef(null);

  // ── Load sidebar conversations on mount ─────────────────────────────────────
  const loadConversations = useCallback(async () => {
    try {
      const data = await agentService.getConversations(40);
      setConvos(data.conversations || []);
    } catch {
      // silently fail — sidebar is non-critical
    }
  }, []);

  // ── Load turns for the active session ────────────────────────────────────────
  const loadHistory = useCallback(async (sessionId, page = 1, append = false) => {
    if (page === 1) setLoading(true);
    else setLoadingMore(true);
    try {
      const data = await agentService.getHistory(sessionId, page, 30);
      const items = (data.items || []).map(item => ([
        { role: 'user',      content: item.message,  timestamp: item.timestamp, id: item.id + '_u' },
        { role: 'assistant', content: item.response, timestamp: item.timestamp, id: item.id + '_a',
          meta: { agent_key: item.agent_key, routing_method: item.routing_method, duration_ms: item.duration_ms } },
      ])).flat();

      setMessages(prev => append ? [...items, ...prev] : items);
      setHasMore(data.has_more || false);
      setHistPage(page);
    } catch {
      if (!append) setMessages([]);
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }, []);

  // On mount: load sidebar + current session history
  useEffect(() => {
    loadConversations();
    loadHistory(activeId, 1, false);
  }, [activeId, loadConversations, loadHistory]);

  // Scroll to bottom when messages change
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  // ── Send ──────────────────────────────────────────────────────────────────────
  const send = async () => {
    const text = input.trim();
    if (!text || sending) return;
    setInput('');
    setSending(true);

    const loadId  = `load_${Date.now()}`;
    const userMsg = { role: 'user',      content: text, timestamp: new Date().toISOString(), id: `u_${Date.now()}` };
    const loadMsg = { role: 'assistant', content: '',   timestamp: new Date().toISOString(), id: loadId, loading: true };
    setMessages(prev => [...prev, userMsg, loadMsg]);

    try {
      const history = messages
        .filter(m => !m.loading)
        .map(m => ({ role: m.role, content: m.content }));

      const isFirst = messages.length === 0;
      const res = await agentService.chat(text, history, activeId, isFirst ? text : null);

      const aiMsg = {
        role: 'assistant', content: res.response || 'Got it!',
        timestamp: new Date().toISOString(), id: `a_${Date.now()}`,
        meta: { agent_key: res.agent_key, routing_method: res.routing_method, duration_ms: res.duration_ms },
      };

      setMessages(prev => prev.filter(m => m.id !== loadId).concat(aiMsg));
      setLastAgent(res.agent_key);

      // Refresh sidebar after each new turn
      loadConversations();
    } catch {
      const errMsg = {
        role: 'assistant', timestamp: new Date().toISOString(), id: `err_${Date.now()}`,
        content: '⚠️ Unable to reach the backend. Make sure uvicorn is running on port 8000.',
      };
      setMessages(prev => prev.filter(m => m.id !== loadId).concat(errMsg));
    } finally {
      setSending(false);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  };

  // ── New chat ──────────────────────────────────────────────────────────────────
  const newChat = () => {
    const sid = startNewSession();
    setActiveId(sid);
    setMessages([]);
    setLastAgent(null);
    setHistPage(1);
    setHasMore(false);
  };

  // ── Switch conversation ───────────────────────────────────────────────────────
  const switchConvo = (sessionId) => {
    if (sessionId === activeId) return;
    activateSession(sessionId);
    setActiveId(sessionId);
    setMessages([]);
    setLastAgent(null);
    setHistPage(1);
  };

  // ── Delete session ────────────────────────────────────────────────────────────
  const deleteConvo = async (sessionId) => {
    try {
      await agentService.deleteSession(sessionId);
      setConvos(prev => prev.filter(c => c.session_id !== sessionId));
      if (sessionId === activeId) newChat();
    } catch { /* ignore */ }
  };

  // ── Load older turns (pagination) ────────────────────────────────────────────
  const loadOlder = () => { if (!hasMore || loadingMore) return; loadHistory(activeId, histPage + 1, true); };

  const onKey = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } };

  const activeConvo = convos.find(c => c.session_id === activeId);

  return (
    <div className="animate-fade-up" style={{ maxWidth: 1200, margin: '0 auto', height: 'calc(100vh - 116px)', display: 'flex', gap: 16 }}>
      {/* ── Sidebar ── */}
      <div style={{ width: 252, flexShrink: 0, background: '#0f172a', border: '1px solid #1e293b', borderRadius: 16, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div style={{ padding: '14px 12px', borderBottom: '1px solid #1e293b', display: 'flex', gap: 8 }}>
          <button className="btn btn-primary" onClick={newChat} style={{ flex: 1, justifyContent: 'center', fontSize: 12.5 }}>
            <MdAdd style={{ fontSize: 16 }} /> New Chat
          </button>
        </div>

        {/* Conversation list */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '8px 8px', display: 'flex', flexDirection: 'column', gap: 2 }}>
          {convos.length === 0 ? (
            <div style={{ padding: '20px 12px', textAlign: 'center', color: '#334155', fontSize: 12 }}>
              <MdHistory style={{ fontSize: 24, marginBottom: 8, display: 'block', margin: '0 auto 8px' }} />
              No conversations yet
            </div>
          ) : convos.map(c => (
            <ConvoItem
              key={c.session_id}
              c={c}
              isActive={c.session_id === activeId}
              onClick={() => switchConvo(c.session_id)}
              onDelete={deleteConvo}
            />
          ))}
        </div>

        {/* Agent legend */}
        <div style={{ margin: '8px', padding: '10px 12px', borderRadius: 12, background: 'linear-gradient(135deg,rgba(99,102,241,.07),rgba(139,92,246,.04))', border: '1px solid rgba(99,102,241,.12)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 5, marginBottom: 7 }}>
            <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#10b981', animation: 'pulse 2s infinite' }} />
            <span style={{ color: '#818cf8', fontSize: 10.5, fontWeight: 700 }}>Orchestrator Active</span>
          </div>
          {Object.entries(AGENT_META).map(([key, m]) => { const Icon = m.icon; return (
            <div key={key} style={{ display: 'flex', alignItems: 'center', gap: 5, marginTop: 3 }}>
              <Icon style={{ color: m.color, fontSize: 10 }} />
              <span style={{ color: '#334155', fontSize: 10 }}>{m.label} Agent</span>
            </div>
          ); })}
        </div>
      </div>

      {/* ── Chat panel ── */}
      <div style={{ flex: 1, background: '#0f172a', border: '1px solid #1e293b', borderRadius: 16, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Header */}
        <div style={{ padding: '13px 20px', borderBottom: '1px solid #1e293b', display: 'flex', alignItems: 'center', gap: 12, background: 'rgba(13,17,23,.5)' }}>
          <div style={{ width: 38, height: 38, borderRadius: 12, background: 'linear-gradient(135deg,#8b5cf6,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 4px 14px rgba(139,92,246,.4)' }}>
            <RiRobot2Fill style={{ color: '#fff', fontSize: 18 }} />
          </div>
          <div style={{ minWidth: 0, flex: 1 }}>
            <h3 style={{ color: '#f8fafc', fontSize: 13.5, fontWeight: 700, marginBottom: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {activeConvo?.title || 'SRB Multi-Agent System'}
            </h3>
            <p style={{ color: '#475569', fontSize: 11.5 }}>Inventory · Marketing · Product · Retail</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0 }}>
            {lastAgent && (() => { const m = AGENT_META[lastAgent]; const Icon = m.icon; return (
              <div style={{ display: 'flex', alignItems: 'center', gap: 4, padding: '3px 9px 3px 6px', background: m.bg, border: `1px solid ${m.color}33`, borderRadius: 99 }}>
                <Icon style={{ color: m.color, fontSize: 11 }} />
                <span style={{ color: m.color, fontSize: 10.5, fontWeight: 600 }}>{m.label}</span>
              </div>
            ); })()}
            <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
              <span style={{ width: 7, height: 7, borderRadius: '50%', background: '#10b981', boxShadow: '0 0 8px #10b981', animation: 'pulse 2s infinite' }} />
              <span style={{ color: '#34d399', fontSize: 12, fontWeight: 600 }}>Active</span>
            </div>
          </div>
        </div>

        {/* Messages area */}
        <div className="chat-messages" style={{ background: '#020617', padding: '20px 20px', flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 16 }}>
          {/* Load older button */}
          {hasMore && (
            <div style={{ textAlign: 'center' }}>
              <button
                onClick={loadOlder}
                disabled={loadingMore}
                style={{ background: '#0f172a', border: '1px solid #1e293b', color: '#64748b', padding: '6px 16px', borderRadius: 8, cursor: 'pointer', fontSize: 12, display: 'inline-flex', alignItems: 'center', gap: 5 }}
              >
                <MdChevronLeft style={{ fontSize: 14 }} />
                {loadingMore ? 'Loading…' : 'Load older messages'}
              </button>
            </div>
          )}

          {loading ? (
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <TypingDots />
            </div>
          ) : messages.length === 0 ? (
            /* Empty / Welcome state */
            <div className="animate-scale-in" style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: '20px 0' }}>
              <div className="animate-float" style={{ width: 64, height: 64, borderRadius: 20, background: 'linear-gradient(135deg,#8b5cf6,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 8px 32px rgba(99,102,241,.4)', marginBottom: 18 }}>
                <RiRobot2Fill style={{ color: '#fff', fontSize: 28 }} />
              </div>
              <h3 style={{ color: '#f8fafc', fontSize: 18, fontWeight: 700, marginBottom: 6 }}>How can I help?</h3>
              <p style={{ color: '#475569', fontSize: 13, maxWidth: 340, lineHeight: 1.6, marginBottom: 10 }}>
                Messages are saved automatically. Previous conversations appear in the sidebar.
              </p>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', justifyContent: 'center', marginBottom: 22 }}>
                {Object.entries(AGENT_META).map(([key, m]) => { const Icon = m.icon; return (
                  <div key={key} style={{ display: 'flex', alignItems: 'center', gap: 4, padding: '4px 10px', borderRadius: 99, background: m.bg, border: `1px solid ${m.color}22` }}>
                    <Icon style={{ color: m.color, fontSize: 11 }} />
                    <span style={{ color: m.color, fontSize: 10.5, fontWeight: 600 }}>{m.label}</span>
                  </div>
                ); })}
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 8, maxWidth: 440 }}>
                {prompts.map(p => (
                  <button key={p.text} onClick={() => { setInput(p.text); inputRef.current?.focus(); }}
                    style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 10, padding: '10px 14px', cursor: 'pointer', textAlign: 'left', transition: 'all .18s', color: '#94a3b8', fontSize: 12.5, display: 'flex', alignItems: 'center', gap: 8 }}
                    onMouseEnter={e => { e.currentTarget.style.borderColor = '#6366f1'; e.currentTarget.style.background = 'rgba(99,102,241,.07)'; e.currentTarget.style.color = '#e2e8f0'; }}
                    onMouseLeave={e => { e.currentTarget.style.borderColor = '#1e293b'; e.currentTarget.style.background = '#0f172a'; e.currentTarget.style.color = '#94a3b8'; }}
                  >
                    <span style={{ fontSize: 15 }}>{p.emoji}</span> {p.text}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, i) => <Bubble key={m.id || i} msg={m} />)
          )}
          <div ref={endRef} />
        </div>

        {/* Input bar */}
        <div style={{ padding: '13px 16px', borderTop: '1px solid #1e293b', background: 'rgba(13,17,23,.6)' }}>
          <div style={{ display: 'flex', gap: 10, alignItems: 'flex-end' }}>
            <div style={{ flex: 1 }}>
              <textarea
                ref={inputRef} id="chat-input" value={input}
                onChange={e => setInput(e.target.value)} onKeyDown={onKey}
                placeholder="Ask about inventory, write a caption, improve a product title…"
                rows={1} className="input"
                style={{ resize: 'none', maxHeight: 120, overflowY: 'auto', paddingRight: 14, lineHeight: 1.5 }}
                onInput={e => { e.target.style.height = 'auto'; e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'; }}
              />
            </div>
            <button id="chat-send" className="btn btn-primary" onClick={send} disabled={!input.trim() || sending}
              style={{ height: 44, padding: '0 16px', flexShrink: 0, borderRadius: 12 }}>
              {sending
                ? <span style={{ width: 16, height: 16, border: '2px solid rgba(255,255,255,.3)', borderTopColor: '#fff', borderRadius: '50%' }} className="animate-spin" />
                : <MdSend style={{ fontSize: 18 }} />}
            </button>
          </div>
          <p style={{ color: '#1e293b', fontSize: 11, textAlign: 'center', marginTop: 7 }}>Enter to send · Shift+Enter for new line · History saved automatically</p>
        </div>
      </div>

      <style>{`
        @keyframes bounce { 0%,80%,100%{transform:scale(0);opacity:.4} 40%{transform:scale(1);opacity:1} }
        .chat-messages::-webkit-scrollbar { width: 4px; }
        .chat-messages::-webkit-scrollbar-track { background: transparent; }
        .chat-messages::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 4px; }
      `}</style>
    </div>
  );
};

export default AgentChatPage;
