"""
Chat History Model — Pydantic schemas for the chat_history MongoDB collection.

Collection schema:
  {
    _id        : ObjectId   (MongoDB auto-generated)
    user_id    : str        (from JWT)
    session_id : str        (browser session, groups turns into conversations)
    title      : str        (auto-generated from first message, max 50 chars)
    message    : str        (user's raw message)
    response   : str        (AI agent's reply)
    agent_used : str        (display name, e.g. "SRB Inventory Agent")
    agent_key  : str        (internal key: inventory / marketing / product / retail)
    intent     : str        (orchestrator intent label)
    confidence : float      (routing confidence 0.0–1.0)
    routing_method : str    (gemini / keyword / default / error_fallback)
    duration_ms : int       (response wall-clock time in ms)
    gemini_active : bool    (whether Gemini was active for this request)
    timestamp  : datetime   (UTC, auto-set on creation)
  }

Indexes (created in database.py on startup):
  - user_id  (for per-user queries)
  - session_id (for per-conversation load)
  - timestamp (desc, for pagination)
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Write model (used when saving a new chat turn) ────────────────────────────
class ChatCreate(BaseModel):
    user_id       : str
    session_id    : str
    title         : str = ""
    message       : str
    response      : str
    agent_used    : str = "SRB Retail Assistant"
    agent_key     : str = "retail"
    intent        : str = "general_query"
    confidence    : float = 0.5
    routing_method: str = "keyword"
    duration_ms   : int = 0
    gemini_active : bool = False
    timestamp     : datetime = Field(default_factory=datetime.utcnow)


# ── Read model (returned by service to route / frontend) ──────────────────────
class ChatResponse(BaseModel):
    id            : str
    user_id       : str
    session_id    : str
    title         : str
    message       : str
    response      : str
    agent_used    : str
    agent_key     : str
    intent        : str
    confidence    : float
    routing_method: str
    duration_ms   : int
    gemini_active : bool
    timestamp     : str   # ISO-8601 string (serialised for JSON)


# ── Conversation summary (shown in sidebar) ───────────────────────────────────
class ConversationSummary(BaseModel):
    session_id  : str
    title       : str                # first message truncated to 50 chars
    agent_key   : str                # agent used in the last turn
    last_message: str                # last user message (preview)
    turn_count  : int                # total turns in this session
    updated_at  : str                # ISO-8601 of the most recent turn


# ── Paginated response wrapper ─────────────────────────────────────────────────
class ChatHistoryPage(BaseModel):
    items      : list
    total      : int
    page       : int
    page_size  : int
    has_more   : bool
