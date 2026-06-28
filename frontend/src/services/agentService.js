import api from './authService';

/**
 * Agent Service — communicates with the SRB Tech Orchestrator + Chat History API.
 *
 * Session management:
 *   - A stable session_id is generated per browser session and stored in sessionStorage.
 *   - When a user opens a past conversation from the sidebar, its session_id is activated.
 *   - On page refresh the active session_id is restored from sessionStorage.
 */

const SESSION_KEY   = 'srb_session_id';
const ACTIVE_SID_KEY = 'srb_active_session';

function newSessionId() {
  return Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
}

/** Return the current active session_id, creating one if needed. */
export function getSessionId() {
  let sid = sessionStorage.getItem(SESSION_KEY);
  if (!sid) {
    sid = newSessionId();
    sessionStorage.setItem(SESSION_KEY, sid);
  }
  return sid;
}

/** Switch to a different (existing) session — used when sidebar item is clicked. */
export function activateSession(sessionId) {
  sessionStorage.setItem(SESSION_KEY, sessionId);
  sessionStorage.setItem(ACTIVE_SID_KEY, sessionId);
}

/** Start a brand-new chat session. */
export function startNewSession() {
  const sid = newSessionId();
  sessionStorage.setItem(SESSION_KEY, sid);
  sessionStorage.removeItem(ACTIVE_SID_KEY);
  return sid;
}

export const agentService = {
  // ── Chat ─────────────────────────────────────────────────────────────────────
  /**
   * Send a message to the orchestrator.
   * The backend auto-saves the turn to MongoDB.
   *
   * @param {string} message
   * @param {Array}  conversationHistory  [{role, content}]
   * @param {string} [sessionId]          Override the current session_id
   * @param {string} [title]              Conversation title (first message)
   */
  chat: async (message, conversationHistory = [], sessionId = null, title = null) => {
    const sid = sessionId || getSessionId();
    const res = await api.post('/api/agent/chat', {
      message,
      conversation_history: conversationHistory,
      session_id          : sid,
      title               : title || message.slice(0, 50),
    });
    return res.data;   // includes session_id, saved, agent_key, routing_method, duration_ms…
  },

  // ── History ───────────────────────────────────────────────────────────────────
  /** Load paginated chat turns for a session. */
  getHistory: async (sessionId, page = 1, pageSize = 50) => {
    const res = await api.get(`/api/agent/history/${sessionId}`, {
      params: { page, page_size: pageSize },
    });
    return res.data;   // { items, total, page, page_size, has_more }
  },

  /** Load all conversation summaries for the sidebar. */
  getConversations: async (limit = 30) => {
    const res = await api.get('/api/agent/conversations', { params: { limit } });
    return res.data;   // { conversations: [...], total }
  },

  /** Delete a single conversation session. */
  deleteSession: async (sessionId) => {
    const res = await api.delete(`/api/agent/history/${sessionId}`);
    return res.data;
  },

  /** Purge ALL chat history for the current user. */
  deleteAllHistory: async () => {
    const res = await api.delete('/api/agent/history');
    return res.data;
  },

  // ── Status ────────────────────────────────────────────────────────────────────
  getStatus: async () => {
    const res = await api.get('/api/agent/status');
    return res.data;
  },
};

export default agentService;
