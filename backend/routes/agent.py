"""
Agent Route — All chat traffic flows through the OrchestratorAgent.
Every turn is automatically persisted to the chat_history MongoDB collection.

Endpoints:
  POST /api/agent/chat                    → orchestrate + auto-save
  GET  /api/agent/history/{session_id}    → paginated turn history
  GET  /api/agent/conversations           → sidebar conversation list
  DELETE /api/agent/history/{session_id} → delete one conversation
  DELETE /api/agent/history              → purge all history for current user
  GET  /api/agent/status                  → agent registry + Gemini availability

Dedicated product endpoints (bypass orchestration):
  POST /api/agent/product/description
  POST /api/agent/product/title
  POST /api/agent/product/tags
  POST /api/agent/product/category
  POST /api/agent/product/pricing
"""

import logging
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agents import orchestrator_agent, product_agent
from agents.orchestrator_agent import get_mcp_manifest
from services import chat_service
from services.gemini_service import is_available
from utils.jwt_handler import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/agent", tags=["AI Agent"])


# ── Schemas ───────────────────────────────────────────────────────────────────────
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[ChatMessage]] = []
    session_id: Optional[str] = None
    title: Optional[str] = None          # client can pass the first message as title


class ChatResponse(BaseModel):
    response: str
    agent_used: str = "SRB Retail Assistant"
    agent_key: str = "retail"
    intent: str = "general_query"
    confidence: float = 0.5
    routing_method: str = "keyword"
    duration_ms: int = 0
    gemini_active: bool = False
    session_id: str = ""                 # echoed back so the client knows which session was used
    saved: bool = False                  # confirms the turn was persisted


class ProductRequest(BaseModel):
    name: str
    category: str = "Other"
    material: str = "N/A"
    price: float = 0.0
    stock: int = 0
    description: str = ""
    original_title: str = ""


# ── Chat — orchestrate + persist ──────────────────────────────────────────────────
@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    http_request: Request,
    current_user: dict = Depends(get_current_user),
):
    """
    Main chat endpoint.
    1. Dispatches to the OrchestratorAgent (Gemini classification → specialist agent).
    2. Automatically saves the turn to MongoDB chat_history.
    3. Returns the full orchestrator response + persistence confirmation.
    """
    history = [
        {"role": m.role, "content": m.content}
        for m in (request.conversation_history or [])
    ]

    # Stable session_id: client supplies it (so page refreshes reuse the same session)
    session_id = request.session_id or str(uuid.uuid4())
    title = request.title or request.message[:50]

    # ── Orchestrate ────────────────────────────────────────────────────────────
    result = await orchestrator_agent.dispatch(
        message=request.message,
        history=history,
        session_id=session_id,
    )

    logger.info(
        "[ChatRoute] user=%s session=%s agent=%s intent=%s method=%s %dms",
        current_user["user_id"],
        session_id,
        result["agent_key"],
        result["intent"],
        result["routing_method"],
        result["duration_ms"],
    )

    # ── Persist ─────────────────────────────────────────────────────────────────
    saved = False
    try:
        await chat_service.save_turn(
            user_id            = current_user["user_id"],
            session_id         = session_id,
            title              = title,
            message            = request.message,
            orchestrator_result= result,
        )
        saved = True
    except Exception as exc:
        # Persistence failure must NOT break the chat response
        logger.error("[ChatRoute] Failed to persist chat turn: %s", exc)

    return ChatResponse(
        response       = result["response"],
        agent_used     = result["agent_used"],
        agent_key      = result["agent_key"],
        intent         = result["intent"],
        confidence     = result["confidence"],
        routing_method = result["routing_method"],
        duration_ms    = result["duration_ms"],
        gemini_active  = result["gemini_active"],
        session_id     = session_id,
        saved          = saved,
    )


# ── History: paginated turns for one session ──────────────────────────────────────
@router.get("/history/{session_id}")
async def get_history(
    session_id: str,
    page     : int = Query(default=1, ge=1, description="1-indexed page number"),
    page_size: int = Query(default=20, ge=1, le=50, description="Turns per page (max 50)"),
    current_user: dict = Depends(get_current_user),
):
    """Return paginated chat turns for a specific conversation session."""
    return await chat_service.get_history(
        user_id   =current_user["user_id"],
        session_id=session_id,
        page      =page,
        page_size =page_size,
    )


# ── Conversations: sidebar list ───────────────────────────────────────────────────
@router.get("/conversations")
async def get_conversations(
    limit: int = Query(default=30, ge=1, le=100, description="Max conversations to return"),
    current_user: dict = Depends(get_current_user),
):
    """Return conversation summaries for the sidebar (grouped by session_id, newest first)."""
    convos = await chat_service.get_conversations(
        user_id=current_user["user_id"],
        limit  =limit,
    )
    return {"conversations": convos, "total": len(convos)}


# ── Delete: one session ───────────────────────────────────────────────────────────
@router.delete("/history/{session_id}")
async def delete_session(
    session_id  : str,
    current_user: dict = Depends(get_current_user),
):
    """Delete all turns in a specific conversation session."""
    return await chat_service.delete_session(
        user_id   =current_user["user_id"],
        session_id=session_id,
    )


# ── Delete: all history ───────────────────────────────────────────────────────────
@router.delete("/history")
async def delete_all_history(current_user: dict = Depends(get_current_user)):
    """Permanently delete ALL chat history for the current user."""
    return await chat_service.delete_all_history(user_id=current_user["user_id"])


# ── Status ────────────────────────────────────────────────────────────────────────
@router.get("/status")
async def agent_status(current_user: dict = Depends(get_current_user)):
    """Return agent registry and Gemini availability."""
    return {
        "status"          : "active",
        "gemini_available": is_available(),
        "routing_mode"    : "gemini_classification" if is_available() else "keyword_fallback",
        "model"           : "gemini-2.0-flash" if is_available() else "rule-based",
        "agents"          : orchestrator_agent.get_agent_registry(),
        "mcp_tools"       : get_mcp_manifest(),
    }


# ── Dedicated Product Agent endpoints ────────────────────────────────────────────
@router.post("/product/description")
async def product_description(req: ProductRequest, current_user: dict = Depends(get_current_user)):
    """Generate an SEO-optimised description for a product."""
    return await product_agent.generate_description(
        name=req.name, category=req.category, material=req.material,
        price=req.price, current_description=req.description,
    )


@router.post("/product/title")
async def product_title(req: ProductRequest, current_user: dict = Depends(get_current_user)):
    """Improve and optimise a product title for SEO."""
    return await product_agent.improve_title(
        original_title=req.original_title or req.name,
        category=req.category, description=req.description,
    )


@router.post("/product/tags")
async def product_tags(req: ProductRequest, current_user: dict = Depends(get_current_user)):
    """Generate SEO tags, search keywords, and long-tail phrases."""
    return await product_agent.suggest_tags(
        name=req.name, category=req.category, description=req.description,
    )


@router.post("/product/category")
async def product_category(req: ProductRequest, current_user: dict = Depends(get_current_user)):
    """Suggest the best-fit category for a product."""
    return await product_agent.suggest_category(
        name=req.name, description=req.description, material=req.material,
    )


@router.post("/product/pricing")
async def product_pricing(req: ProductRequest, current_user: dict = Depends(get_current_user)):
    """Suggest an optimised pricing strategy."""
    return await product_agent.suggest_pricing(
        name=req.name, category=req.category,
        current_price=req.price, stock=req.stock, material=req.material,
    )
