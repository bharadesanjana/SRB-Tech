"""
Chat History Service — All MongoDB operations for the chat_history collection.

Public API:
  save_turn(user_id, session_id, title, message, orchestrator_result) -> ChatResponse
  get_history(user_id, session_id, page, page_size)                   -> ChatHistoryPage
  get_conversations(user_id, limit)                                    -> list[ConversationSummary]
  delete_session(user_id, session_id)                                  -> dict
  delete_all_history(user_id)                                          -> dict
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException

from config.database import get_database
from models.chat_model import (
    ChatCreate,
    ChatHistoryPage,
    ChatResponse,
    ConversationSummary,
)

logger = logging.getLogger(__name__)


# ── Serialiser ────────────────────────────────────────────────────────────────
def _serialize(doc: dict) -> dict:
    """Convert a MongoDB chat document to a JSON-safe dict."""
    doc["id"]        = str(doc.pop("_id"))
    doc["timestamp"] = doc["timestamp"].isoformat() if isinstance(doc.get("timestamp"), datetime) else str(doc.get("timestamp", ""))
    return doc


# ── Write ──────────────────────────────────────────────────────────────────────
async def save_turn(
    user_id            : str,
    session_id         : str,
    title              : str,
    message            : str,
    orchestrator_result: Dict[str, Any],
) -> dict:
    """
    Persist a single chat turn (user message + AI response) to MongoDB.

    Args:
        user_id             : Authenticated user's ID (from JWT).
        session_id          : Browser-session UUID (groups turns into conversations).
        title               : Conversation title (first message, truncated).
        message             : Raw user message.
        orchestrator_result : Full dict returned by orchestrator_agent.dispatch().

    Returns:
        Serialised ChatResponse dict.
    """
    db = get_database()
    if db is None:
        logger.error("[ChatService] save_turn called before MongoDB connected.")
        raise HTTPException(status_code=503, detail="Database not available.")

    doc = ChatCreate(
        user_id        = user_id,
        session_id     = session_id,
        title          = title[:50] if title else message[:50],
        message        = message,
        response       = orchestrator_result.get("response", ""),
        agent_used     = orchestrator_result.get("agent_used", "SRB Retail Assistant"),
        agent_key      = orchestrator_result.get("agent_key", "retail"),
        intent         = orchestrator_result.get("intent", "general_query"),
        confidence     = float(orchestrator_result.get("confidence", 0.5)),
        routing_method = orchestrator_result.get("routing_method", "keyword"),
        duration_ms    = int(orchestrator_result.get("duration_ms", 0)),
        gemini_active  = bool(orchestrator_result.get("gemini_active", False)),
        timestamp      = datetime.utcnow(),
    ).model_dump()

    result = await db.chat_history.insert_one(doc)
    saved  = await db.chat_history.find_one({"_id": result.inserted_id})

    logger.info(
        "[ChatService] Saved turn for user=%s session=%s agent=%s",
        user_id, session_id, doc["agent_key"],
    )
    return _serialize(saved)


# ── Read: paginated turn history for one session ──────────────────────────────
async def get_history(
    user_id   : str,
    session_id: str,
    page      : int = 1,
    page_size : int = 20,
) -> Dict[str, Any]:
    """
    Return paginated chat turns for a specific conversation session.

    Args:
        user_id   : Authenticated user's ID.
        session_id: Session UUID to load.
        page      : 1-indexed page number.
        page_size : Number of turns per page (max 50).

    Returns:
        ChatHistoryPage dict.
    """
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available.")

    page_size = min(page_size, 50)
    skip      = (page - 1) * page_size

    query = {"user_id": user_id, "session_id": session_id}
    total = await db.chat_history.count_documents(query)

    cursor = (
        db.chat_history
        .find(query)
        .sort("timestamp", 1)           # chronological order within session
        .skip(skip)
        .limit(page_size)
    )
    docs = await cursor.to_list(length=page_size)

    return {
        "items"    : [_serialize(d) for d in docs],
        "total"    : total,
        "page"     : page,
        "page_size": page_size,
        "has_more" : (skip + page_size) < total,
    }


# ── Read: conversation list for the sidebar ───────────────────────────────────
async def get_conversations(
    user_id: str,
    limit  : int = 30,
) -> List[Dict[str, Any]]:
    """
    Return a list of distinct conversations (grouped by session_id) for
    display in the chat sidebar, ordered by most recently active.

    Each item is a ConversationSummary:
        session_id, title, agent_key, last_message, turn_count, updated_at

    Args:
        user_id: Authenticated user's ID.
        limit  : Max conversations to return (default 30).

    Returns:
        List of ConversationSummary dicts.
    """
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available.")

    pipeline = [
        # Only this user's messages
        {"$match": {"user_id": user_id}},

        # Group by session — keep the LAST document's fields for summary
        {
            "$group": {
                "_id"        : "$session_id",
                "title"      : {"$first": "$title"},
                "agent_key"  : {"$last": "$agent_key"},
                "last_message": {"$last": "$message"},
                "turn_count" : {"$sum": 1},
                "updated_at" : {"$max": "$timestamp"},
            }
        },

        # Most recent first
        {"$sort": {"updated_at": -1}},

        {"$limit": limit},
    ]

    docs = await db.chat_history.aggregate(pipeline).to_list(length=limit)

    return [
        {
            "session_id"  : d["_id"],
            "title"       : d.get("title", "Untitled Conversation"),
            "agent_key"   : d.get("agent_key", "retail"),
            "last_message": d.get("last_message", "")[:80],
            "turn_count"  : d.get("turn_count", 0),
            "updated_at"  : d["updated_at"].isoformat() if isinstance(d.get("updated_at"), datetime) else "",
        }
        for d in docs
    ]


# ── Delete: single session ────────────────────────────────────────────────────
async def delete_session(user_id: str, session_id: str) -> Dict[str, Any]:
    """Delete all turns belonging to one conversation session."""
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available.")

    result = await db.chat_history.delete_many(
        {"user_id": user_id, "session_id": session_id}
    )
    logger.info(
        "[ChatService] Deleted %d turns for user=%s session=%s",
        result.deleted_count, user_id, session_id,
    )
    return {
        "deleted"   : result.deleted_count,
        "session_id": session_id,
        "message"   : f"Deleted {result.deleted_count} message(s).",
    }


# ── Delete: all history for a user ────────────────────────────────────────────
async def delete_all_history(user_id: str) -> Dict[str, Any]:
    """Delete every chat turn for a user — use with caution."""
    db = get_database()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not available.")

    result = await db.chat_history.delete_many({"user_id": user_id})
    logger.info(
        "[ChatService] Purged ALL chat history for user=%s (%d documents).",
        user_id, result.deleted_count,
    )
    return {
        "deleted": result.deleted_count,
        "message": f"All {result.deleted_count} chat record(s) deleted.",
    }
