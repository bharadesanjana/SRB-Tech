"""
Orchestrator Agent — Central brain for the SRB Tech multi-agent system.

Architecture:
  ┌─────────────────────────────────────────────────────┐
  │                  User Message                        │
  └────────────────────┬────────────────────────────────┘
                       │
                       ▼
          ┌────────────────────────┐
          │   OrchestratorAgent    │  ← intent classify (Gemini → keyword)
          │                        │
          │  ┌──────────────┐    │  ← MCP tool call (structured data)
          │  │  SRBMCPServer  │    │
          │  └──────────────┘    │
          └────────────┬───────────┘
          ┌─────────┬────────────┬─────────┬─────────┐
          ▼            ▼            ▼            ▼
    Inventory     Marketing     Product      Retail
      Agent         Agent        Agent       Agent
   (stock/ops)  (social/promo) (SEO/copy)  (general)

MCP tool dispatch (intent → tool):
  inventory_analysis   → get_low_stock_products | get_products
  marketing_content    → generate_marketing_content
  product_optimisation → generate_product_description
  general_retail       → (no tool — direct agent)

Intent detection:
  1. Gemini classifies intent from message + conversation context.
  2. Keyword rules serve as a deterministic fallback if Gemini is unavailable.

Every dispatch is logged with:
  - timestamp, session_id, raw message, detected intent, agent chosen,
    mcp_tool_used, duration_ms, gemini_used, success.

Response schema:
  {
      "agent_used"     : str   — display name of the chosen specialist agent
      "agent_key"      : str   — internal key: "inventory" | "marketing" | "product" | "retail"
      "response"       : str   — human-readable answer from the chosen agent
      "intent"         : str   — detected intent label
      "confidence"     : float — intent classification confidence (0.0 – 1.0)
      "routing_method" : str   — "gemini" | "keyword" | "default"
      "mcp_tool_used"  : str   — name of MCP tool invoked ("" if none)
      "mcp_tool_result": dict  — raw tool output (empty dict if no tool called)
      "duration_ms"    : int   — total wall-clock time in milliseconds
      "gemini_active"  : bool  — whether the Gemini client is configured
  }
"""

import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from services.gemini_service import generate_json, is_available
from agents import inventory_agent, marketing_agent, product_agent, retail_agent
from mcp import mcp_server as mcp

from google.adk import Agent, Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

logger = logging.getLogger(__name__)

# Register all specialist agents under ADK Orchestrator
orchestrator_agent = Agent(
    name="orchestrator_agent",
    description="Central routing and coordination agent for SRB Tech.",
    model="gemini-2.0-flash",
    instruction="You are the orchestrator agent for SRB Tech. Classify user intent and coordinate with specialist sub-agents.",
    sub_agents=[
        inventory_agent.inventory_agent,
        marketing_agent.marketing_agent,
        product_agent.product_agent,
        retail_agent.retail_agent,
    ]
)

_session_service = InMemorySessionService()


# ── Agent registry ────────────────────────────────────────────────────────────────
_AGENTS: Dict[str, Dict[str, Any]] = {
    "inventory": {
        "display_name" : "SRB Inventory Agent",
        "description"  : "Handles stock levels, low-stock alerts, restocking, and inventory analytics.",
        "handler"      : inventory_agent.handle,
    },
    "marketing": {
        "display_name" : "SRB Marketing Agent",
        "description"  : "Creates Instagram captions, hashtags, WhatsApp campaigns, and seasonal campaign ideas.",
        "handler"      : marketing_agent.handle,
    },
    "product": {
        "display_name" : "SRB Product Agent",
        "description"  : "Generates SEO descriptions, improves titles, suggests tags, categories, and pricing.",
        "handler"      : product_agent.handle,
    },
    "retail": {
        "display_name" : "SRB Retail Assistant",
        "description"  : "General-purpose retail AI assistant for business intelligence and Q&A.",
        "handler"      : retail_agent.process_chat,
    },
}

# ── Keyword fallback tables ───────────────────────────────────────────────────────
_KEYWORD_RULES: List[Dict[str, Any]] = [
    {
        "agent"      : "inventory",
        "intent"     : "inventory_analysis",
        "confidence" : 0.90,
        "keywords"   : [
            "low stock", "out of stock", "stock level", "restock", "reorder",
            "replenish", "warehouse", "running low", "inventory", "how many units",
            "units left", "stock alert", "stockout", "available stock",
            "inventory value", "total value", "portfolio value", "stock value",
        ],
    },
    {
        "agent"      : "marketing",
        "intent"     : "marketing_content",
        "confidence" : 0.90,
        "keywords"   : [
            "instagram", "caption", "hashtag", "whatsapp", "campaign",
            "broadcast", "social media", "promotion", "marketing", "advertisement",
            "tagline", "slogan", "post idea", "seasonal sale", "festival offer",
            "write a post", "promo", "ad copy",
        ],
    },
    {
        "agent"      : "product",
        "intent"     : "product_optimisation",
        "confidence" : 0.90,
        "keywords"   : [
            "product description", "seo description", "write description",
            "improve title", "product title", "rename product",
            "seo tags", "suggest tags", "keywords for",
            "what category", "categorize", "categorise", "classify product",
            "pricing strategy", "suggest price", "how much should i charge",
            "optimize product", "product copy",
        ],
    },
    {
        "agent"      : "retail",
        "intent"     : "general_retail",
        "confidence" : 0.70,
        "keywords"   : [
            "summary", "overview", "dashboard", "business performance",
            "kpi", "report", "most expensive", "cheapest", "affordable",
            "total value", "portfolio", "hello", "hi", "help", "what can you",
        ],
    },
]


# ── Gemini intent classifier ──────────────────────────────────────────────────────
_CLASSIFICATION_PROMPT_TEMPLATE = """You are the routing brain of an AI multi-agent retail platform called SRB Tech.
Your only job is to classify the user's message into exactly one agent intent.

AVAILABLE AGENTS:
{agent_descriptions}

CONVERSATION HISTORY (last 4 turns):
{history_text}

USER MESSAGE: {message}

TASK: Classify the intent of the user message and return a JSON object with EXACTLY these keys:
- "agent_key"   : One of: "inventory", "marketing", "product", "retail"
- "intent"      : A short snake_case label describing what the user wants (e.g. "low_stock_check", "instagram_caption", "seo_description", "pricing_advice", "general_query")
- "confidence"  : A float between 0.0 and 1.0 representing your classification confidence
- "reasoning"   : A single sentence justifying your choice

Only return the JSON object. No additional text."""


async def _gemini_classify(
    message: str,
    history: List[Dict],
) -> Optional[Dict[str, Any]]:
    """Use Gemini to classify user intent into one of the 4 agent domains."""
    if not is_available():
        return None

    # Build agent descriptions block
    agent_lines = "\n".join(
        f'- "{key}": {info["description"]}'
        for key, info in _AGENTS.items()
    )

    # Build condensed history (last 4 turns)
    history_lines = []
    for turn in history[-4:]:
        role = "User" if turn.get("role") == "user" else "Assistant"
        content = str(turn.get("content", ""))[:120]  # truncate long turns
        history_lines.append(f"  {role}: {content}")
    history_text = "\n".join(history_lines) if history_lines else "  (no previous turns)"

    prompt = _CLASSIFICATION_PROMPT_TEMPLATE.format(
        agent_descriptions=agent_lines,
        history_text=history_text,
        message=message,
    )

    result = generate_json(prompt)
    if not result:
        return None

    # Validate agent key
    agent_key = result.get("agent_key", "")
    if agent_key not in _AGENTS:
        logger.warning(
            "[Orchestrator] Gemini returned unknown agent_key '%s', discarding.", agent_key
        )
        return None

    # Validate confidence is numeric
    try:
        result["confidence"] = float(result.get("confidence", 0.8))
    except (TypeError, ValueError):
        result["confidence"] = 0.8

    return result


def _keyword_classify(message: str) -> Dict[str, Any]:
    """Deterministic keyword-based fallback classifier."""
    msg_lower = message.lower()

    for rule in _KEYWORD_RULES:
        if any(kw in msg_lower for kw in rule["keywords"]):
            return {
                "agent_key"  : rule["agent"],
                "intent"     : rule["intent"],
                "confidence" : rule["confidence"],
                "reasoning"  : f"Keyword match on rule for '{rule['agent']}' agent.",
            }

    # Default to retail for unrecognised messages
    return {
        "agent_key"  : "retail",
        "intent"     : "general_query",
        "confidence" : 0.50,
        "reasoning"  : "No specific keyword or Gemini classification matched; defaulting to retail agent.",
    }


async def _invoke_mcp_tool(intent: str, message: str) -> Dict[str, Any]:
    """Invoke appropriate MCP tool based on detected intent."""
    tool_map = {
        "inventory_analysis"  : ("get_low_stock_products", {}),
        "marketing_content"   : ("generate_marketing_content", {"content_type": "instagram_caption", "product_name": message[:80]}),
        "product_optimisation": ("generate_product_description", {"name": message[:80]}),
    }
    
    if intent not in tool_map:
        return {}

    tool_name, params = tool_map[intent]
    return await mcp.call_tool(tool_name, params)


# ── Core dispatch ─────────────────────────────────────────────────────────────────
async def dispatch(
    message: str,
    history: List[Dict],
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    The main orchestrator entry point.

    1. Attempts Gemini-powered intent classification.
    2. Falls back to keyword rules if Gemini is unavailable or returns an invalid result.
    3. Dispatches to the chosen specialist agent.
    4. Returns a fully structured OrchestratorResponse dict.

    Args:
        message    : Raw user message string.
        history    : List of previous {role, content} turn dicts.
        session_id : Optional session identifier for log correlation.

    Returns:
        {
            agent_used, agent_key, response, intent,
            confidence, routing_method, duration_ms, gemini_active
        }
    """
    if not session_id:
        session_id = str(uuid.uuid4())[:8]

    start_time = time.monotonic()
    logger.info(
        "[Orchestrator][%s] Received message: %.80s",
        session_id,
        message,
    )

    # ── Step 1: Intent classification ─────────────────────────────────────────
    routing_method = "gemini"
    classification = await _gemini_classify(message, history)

    if classification:
        logger.info(
            "[Orchestrator][%s] Gemini classified → agent='%s' intent='%s' confidence=%.2f | %s",
            session_id,
            classification["agent_key"],
            classification["intent"],
            classification["confidence"],
            classification.get("reasoning", ""),
        )
    else:
        routing_method = "keyword"
        classification = _keyword_classify(message)
        logger.info(
            "[Orchestrator][%s] Keyword classified → agent='%s' intent='%s' confidence=%.2f",
            session_id,
            classification["agent_key"],
            classification["intent"],
            classification["confidence"],
        )

    agent_key  = classification["agent_key"]
    intent     = classification["intent"]
    confidence = classification["confidence"]

    # ── Step 2: MCP tool call (structured data fetch) ───────────────────────
    mcp_tool_used   = ""
    mcp_tool_result : Dict[str, Any] = {}

    mcp_result = await _invoke_mcp_tool(intent, message)
    if mcp_result and not mcp_result.get("error"):
        mcp_tool_used = intent # Simplified for mapping
        mcp_tool_result = mcp_result
        logger.info("[Orchestrator][%s] MCP tool succeeded.", session_id)

    # ── Step 3: Dispatch to specialist agent ────────────────────────────────
    agent_info = _AGENTS[agent_key]
    logger.info(
        "[Orchestrator][%s] Dispatching to %s",
        session_id,
        agent_info["display_name"],
    )

    try:
        handler  = agent_info["handler"]
        response = await handler(message, history)
        success  = True
        logger.info(
            "[Orchestrator][%s] %s responded successfully (%.0f chars).",
            session_id,
            agent_info["display_name"],
            len(response),
        )
    except Exception as exc:
        success = False
        logger.error(
            "[Orchestrator][%s] %s raised an exception: %s — using fallback.",
            session_id,
            agent_info["display_name"],
            exc,
            exc_info=True,
        )
        # Try the retail agent as the final safety net
        try:
            response = await retail_agent.process_chat(message, history)
            agent_key         = "retail"
            agent_info        = _AGENTS["retail"]
            routing_method    = "error_fallback"
        except Exception as fallback_exc:
            logger.critical(
                "[Orchestrator][%s] Retail fallback also failed: %s",
                session_id,
                fallback_exc,
            )
            response = (
                "⚠️ I encountered an unexpected error processing your request. "
                "Please try again in a moment."
            )

    duration_ms = int((time.monotonic() - start_time) * 1000)
    logger.info(
        "[Orchestrator][%s] Done in %dms | agent=%s | success=%s | routing=%s",
        session_id,
        duration_ms,
        agent_key,
        success,
        routing_method,
    )

    return {
        "agent_used"     : agent_info["display_name"],
        "agent_key"      : agent_key,
        "response"       : response,
        "intent"         : intent,
        "confidence"     : round(confidence, 3),
        "routing_method" : routing_method,
        "mcp_tool_used"  : mcp_tool_used,
        "mcp_tool_result": mcp_tool_result,
        "duration_ms"    : duration_ms,
        "gemini_active"  : is_available(),
    }


# ── Introspection helpers ────────────────────────────────────────────────────────
def get_agent_registry() -> List[Dict[str, str]]:
    """Return the agent registry for status/documentation endpoints."""
    return [
        {
            "key"         : key,
            "display_name": info["display_name"],
            "description" : info["description"],
        }
        for key, info in _AGENTS.items()
    ]


def get_mcp_manifest() -> List[Dict[str, Any]]:
    """Return the MCP server's full tool manifest (ADK-compatible)."""
    return mcp.list_tools()
