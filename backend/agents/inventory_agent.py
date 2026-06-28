"""
Inventory Agent — Handles stock analysis, inventory summaries, and restock recommendations.

Uses the shared GeminiService for intelligent analysis when available;
falls back to deterministic rule-based logic so answers are always returned.
"""
from typing import List, Dict
import logging

from google.adk import Agent, Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

from services.product_service import get_all_products, get_product_stats
from services.gemini_service import generate_text, is_available

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the Inventory Agent for SRB Tech, a Smart Retail Business Technology platform.
You specialise in inventory management, stock analysis, and restock recommendations.

Your capabilities:
- Analyse stock levels and identify products that need restocking
- Calculate total inventory value and provide financial summaries
- Recommend reorder quantities based on current stock levels
- Provide category-wise inventory breakdowns
- Alert on out-of-stock and low-stock items (threshold: 10 units)

Always base your responses on the real product data provided. Format answers using
bullet points and headers. Use emojis sparingly for visual clarity. Be concise but thorough."""

# Initialize ADK Agent
inventory_agent = Agent(
    name="inventory_agent",
    description="Handles stock levels, low-stock alerts, restocking, and inventory analytics.",
    model="gemini-2.0-flash",
    instruction=SYSTEM_PROMPT,
)

_session_service = InMemorySessionService()

# ── Context builder ───────────────────────────────────────────────────────────────
async def _get_context() -> str:
    """Build a formatted context string from live product data."""
    products = await get_all_products()
    stats = await get_product_stats()

    if not products:
        return "DATABASE: No products in inventory."

    lines = [
        f"INVENTORY STATS: {stats.get('total', 0)} products | "
        f"Value: ${stats.get('total_value', 0):,.2f} | "
        f"Low stock: {stats.get('low_stock', 0)} | "
        f"Out of stock: {stats.get('out_of_stock', 0)}",
        "",
        "PRODUCT LIST:",
    ]
    for p in products:
        status = "OUT_OF_STOCK" if p["stock"] == 0 else ("LOW" if p["stock"] <= 10 else "OK")
        lines.append(
            f"  - {p['name']} | Category: {p['category']} | "
            f"Price: ${p['price']:.2f} | Stock: {p['stock']} | Status: {status}"
        )
    return "\n".join(lines)


# ── Main handler ──────────────────────────────────────────────────────────────────
async def handle(message: str, history: List[Dict]) -> str:
    """
    Process an inventory-related query using ADK Agent and Runner.
    """
    context = await _get_context()

    if is_available():
        try:
            # Re-initialize instruction with active context
            inventory_agent.instruction = f"{SYSTEM_PROMPT}\n\nCURRENT INVENTORY DATA:\n{context}"
            runner = Runner(
                agent=inventory_agent,
                session_service=_session_service,
                app_name="srb_tech_app",
                auto_create_session=True,
            )
            msg_content = types.Content(parts=[types.Part.from_text(text=message)])
            events = list(runner.run(user_id="user", session_id="inventory_session", new_message=msg_content))
            response_text = "".join(
                p.text for e in events if e.content and e.content.parts for p in e.content.parts if p.text
            )
            if response_text:
                return response_text.strip()
        except Exception as e:
            logger.warning("[InventoryAgent] ADK Runner execution failed: %s. Falling back.", e)

    # Fallback path
    return await _fallback(message, context)


# ── Rule-based fallback ───────────────────────────────────────────────────────────
async def _fallback(message: str, context: str) -> str:
    msg = message.lower()
    products = await get_all_products()
    stats = await get_product_stats()

    if any(k in msg for k in ["low stock", "restock", "reorder", "running low", "out of stock"]):
        low = [p for p in products if p["stock"] <= 10]
        if not low:
            return "✅ All products have healthy stock levels (above 10 units)."
        lines = ["⚠️ **Low Stock Alert** — Products needing attention:\n"]
        for p in sorted(low, key=lambda x: x["stock"]):
            icon = "🔴 OUT" if p["stock"] == 0 else "🟡 LOW"
            suggested = max(50 - p["stock"], 10)
            lines.append(
                f"  {icon} **{p['name']}** — {p['stock']} units left | "
                f"Suggest ordering: {suggested} units"
            )
        lines.append(f"\nTotal: {len(low)} products need restocking")
        return "\n".join(lines)

    if any(k in msg for k in ["summary", "overview", "inventory", "value", "total"]):
        cats: Dict[str, Dict] = {}
        for p in products:
            c = p.get("category", "Other")
            if c not in cats:
                cats[c] = {"count": 0, "value": 0.0}
            cats[c]["count"] += 1
            cats[c]["value"] += p["price"] * p["stock"]
        cat_str = "\n".join(
            f"  - {k}: {v['count']} items (${v['value']:,.2f})"
            for k, v in sorted(cats.items(), key=lambda x: -x[1]["count"])
        )
        return (
            f"📦 **Inventory Summary**\n\n"
            f"- Total Products: {stats.get('total', 0)}\n"
            f"- Total Value: ${stats.get('total_value', 0):,.2f}\n"
            f"- Low Stock: {stats.get('low_stock', 0)} products\n"
            f"- Out of Stock: {stats.get('out_of_stock', 0)} products\n\n"
            f"**By Category:**\n{cat_str}"
        )

    return (
        f"I can help with inventory analysis. "
        f"I'm tracking **{len(products)}** products worth **${stats.get('total_value', 0):,.2f}**. "
        f"Ask about low stock, inventory summary, or restock recommendations."
    )
