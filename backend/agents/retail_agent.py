"""
Retail Agent — Orchestrates AI responses for the SRB Tech chat API.

Flow:
  1. Build a rich context string from live product data in MongoDB.
  2. Send it + the user message to Gemini (gemini-2.0-flash) for a natural response.
  3. If Gemini is unavailable or fails, fall back to structured rule-based responses
     so the chat always returns a useful answer.
"""
from typing import List, Dict
import logging

from google.adk import Agent, Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

from services.product_service import get_all_products, get_product_stats
from services.gemini_service import generate_text, is_available

logger = logging.getLogger(__name__)

# Initialize ADK Agent
retail_agent = Agent(
    name="retail_agent",
    description="General-purpose retail AI assistant for business intelligence and Q&A.",
    model="gemini-2.0-flash",
    instruction="You are the SRB Tech AI Retail Assistant — an intelligent business advisor. Answer customer/manager Q&A using live inventory details.",
)

_session_service = InMemorySessionService()


# ── System Prompt ────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are the SRB Tech AI Retail Assistant — an intelligent business advisor for
a Smart Retail Business Technology platform. You help retail managers with:

• Inventory analysis — stock levels, low-stock alerts, restock planning
• Product insights — pricing, categories, material composition
• Business intelligence — portfolio value, category breakdowns, KPIs
• Actionable recommendations — what to reorder, what's selling, what to watch

Rules:
- Always base answers on the REAL inventory data provided below.
- Be concise, professional, and use bullet points or tables for structured data.
- Use emojis sparingly for readability (📦 ⚠️ ✅ 💰 📊 etc.).
- If asked something outside retail/inventory scope, politely redirect to what you can help with.
- Do NOT make up product data — only use what's given.
"""


# ── Context builder ───────────────────────────────────────────────────────────────
async def _build_context() -> str:
    """Return a formatted string of the live inventory data to inject into prompts."""
    products = await get_all_products()
    stats = await get_product_stats()

    if not products:
        return "INVENTORY: Empty — no products in the database yet."

    header = (
        f"INVENTORY SNAPSHOT\n"
        f"  Total SKUs: {stats.get('total', 0)}\n"
        f"  Total Value: ${stats.get('total_value', 0):,.2f}\n"
        f"  Low Stock (≤10 units): {stats.get('low_stock', 0)} products\n"
        f"  Out of Stock: {stats.get('out_of_stock', 0)} products\n"
    )

    rows = ["\nPRODUCT LIST (name | category | price | stock | status)"]
    for p in products:
        if p["stock"] == 0:
            status = "OUT_OF_STOCK"
        elif p["stock"] <= 10:
            status = "LOW_STOCK"
        else:
            status = "OK"
        rows.append(
            f"  - {p['name']} | {p['category']} | ${p['price']:.2f} | {p['stock']} units | {status}"
        )

    return header + "\n".join(rows)


# ── Main entry point ──────────────────────────────────────────────────────────────
async def process_chat(message: str, history: List[Dict]) -> str:
    """
    Process a user chat message and return an AI response.
    """
    context = await _build_context()

    if is_available():
        try:
            # Inject history context and inventory snapshot into instructions
            history_text = ""
            if history:
                history_lines = []
                for turn in history[-6:]:
                    role = "User" if turn["role"] == "user" else "Assistant"
                    history_lines.append(f"{role}: {turn['content']}")
                history_text = "\nCONVERSATION HISTORY:\n" + "\n".join(history_lines) + "\n"

            retail_agent.instruction = f"{SYSTEM_PROMPT}\n\nLIVE INVENTORY DATA:\n{context}\n{history_text}"
            
            runner = Runner(
                agent=retail_agent,
                session_service=_session_service,
                app_name="srb_tech_app",
                auto_create_session=True,
            )
            msg_content = types.Content(parts=[types.Part.from_text(text=message)])
            events = list(runner.run(user_id="user", session_id="retail_session", new_message=msg_content))
            response_text = "".join(
                p.text for e in events if e.content and e.content.parts for p in e.content.parts if p.text
            )
            if response_text:
                return response_text.strip()
        except Exception as e:
            logger.warning("[RetailAgent] ADK Runner execution failed: %s. Falling back.", e)

    # Fallback path
    return await _rule_based_response(message)



# ── Rule-based fallback ───────────────────────────────────────────────────────────
async def _rule_based_response(message: str) -> str:
    """Keyword-driven structured responses used when Gemini is unavailable."""
    msg = message.lower()
    products = await get_all_products()
    stats = await get_product_stats()

    # Greeting
    if any(k in msg for k in ["hello", "hi", "hey", "help"]):
        return (
            "👋 Hello! I'm the SRB Tech AI Retail Assistant. I can help you with:\n\n"
            "• 📦 Inventory analysis and stock management\n"
            "• ⚠️ Low-stock alerts and reorder recommendations\n"
            "• 💰 Portfolio value and pricing insights\n"
            "• 📂 Category breakdowns\n"
            "• 📊 Business intelligence summaries\n\n"
            "What would you like to know today?"
        )

    # Low stock / restock / reorder
    if any(k in msg for k in ["low stock", "restock", "reorder", "running low", "out of stock"]):
        low = [p for p in products if p["stock"] <= 10]
        if not low:
            return "✅ Great news! All products have healthy stock levels (above 10 units)."
        lines = ["⚠️ **Low Stock Alert** — Products needing attention:\n"]
        for p in sorted(low, key=lambda x: x["stock"]):
            icon = "🔴 OUT" if p["stock"] == 0 else "🟡 LOW"
            suggested = max(50 - p["stock"], 10)
            lines.append(
                f"{icon} **{p['name']}** — {p['stock']} units left | "
                f"Price: ${p['price']:.2f} | Suggest ordering: {suggested} units"
            )
        lines.append(f"\n📌 Total: {len(low)} products need restocking")
        return "\n".join(lines)

    # Inventory / summary / overview / value
    if any(k in msg for k in ["summary", "overview", "inventory", "value", "total"]):
        cats: Dict[str, Dict] = {}
        for p in products:
            c = p.get("category", "Other")
            if c not in cats:
                cats[c] = {"count": 0, "value": 0.0}
            cats[c]["count"] += 1
            cats[c]["value"] += p["price"] * p["stock"]
        cat_str = "\n".join(
            f"  • {k}: {v['count']} items (${v['value']:,.2f})"
            for k, v in sorted(cats.items(), key=lambda x: -x[1]["count"])
        )
        return (
            f"📦 **Inventory Summary**\n\n"
            f"🔢 Total Products: {stats.get('total', 0)}\n"
            f"💰 Total Portfolio Value: ${stats.get('total_value', 0):,.2f}\n"
            f"⚠️ Low Stock Items: {stats.get('low_stock', 0)}\n"
            f"🔴 Out of Stock: {stats.get('out_of_stock', 0)}\n\n"
            f"📂 **By Category:**\n{cat_str}"
        )

    # Most expensive
    if any(k in msg for k in ["expensive", "costly", "highest price", "priciest"]):
        top5 = sorted(products, key=lambda x: x["price"], reverse=True)[:5]
        if not top5:
            return "No products found in the database."
        lines = ["💎 **Top 5 Most Expensive Products:**\n"]
        for i, p in enumerate(top5, 1):
            lines.append(f"{i}. **{p['name']}** — ${p['price']:.2f} ({p['category']})")
        return "\n".join(lines)

    # Cheapest / affordable
    if any(k in msg for k in ["cheap", "affordable", "lowest price", "budget"]):
        bottom5 = sorted(products, key=lambda x: x["price"])[:5]
        if not bottom5:
            return "No products found in the database."
        lines = ["💚 **Top 5 Most Affordable Products:**\n"]
        for i, p in enumerate(bottom5, 1):
            lines.append(f"{i}. **{p['name']}** — ${p['price']:.2f} ({p['category']})")
        return "\n".join(lines)

    # Category breakdown
    if any(k in msg for k in ["category", "categories", "breakdown", "department"]):
        cats: Dict[str, Dict] = {}
        for p in products:
            c = p.get("category", "Other")
            if c not in cats:
                cats[c] = {"count": 0, "total_value": 0.0}
            cats[c]["count"] += 1
            cats[c]["total_value"] += p["price"] * p["stock"]
        if not cats:
            return "No products found. Add some products first!"
        lines = ["📂 **Category Breakdown:**\n"]
        for cat, info in sorted(cats.items(), key=lambda x: -x[1]["count"]):
            lines.append(
                f"• **{cat}**: {info['count']} products | Value: ${info['total_value']:,.2f}"
            )
        return "\n".join(lines)

    # Reorder recommendations
    if any(k in msg for k in ["reorder", "recommend", "recommendation"]):
        needs = [p for p in products if p["stock"] <= 20]
        if not needs:
            return "✅ All products have sufficient stock. No immediate reorders needed."
        lines = ["📋 **Reorder Recommendations:**\n"]
        for p in sorted(needs, key=lambda x: x["stock"]):
            suggested = max(50 - p["stock"], 10)
            lines.append(
                f"• **{p['name']}** — Current: {p['stock']} units | Suggest ordering: {suggested} units"
            )
        return "\n".join(lines)

    # Business summary / KPI
    if any(k in msg for k in ["business", "kpi", "performance", "health", "report"]):
        return (
            f"📊 **Business Intelligence Summary**\n\n"
            f"🏪 **Inventory Health:** "
            f"{'🟢 Good' if stats.get('low_stock', 0) < 3 else '🟡 Needs Attention'}\n\n"
            f"📦 Total SKUs: {stats.get('total', 0)}\n"
            f"💰 Portfolio Value: ${stats.get('total_value', 0):,.2f}\n"
            f"⚠️ Items Needing Restock: {stats.get('low_stock', 0)}\n"
            f"🔴 Out of Stock: {stats.get('out_of_stock', 0)}\n\n"
            f"💡 **Recommendation:** "
            f"{'Focus on restocking low-inventory items to avoid stockouts.' if stats.get('low_stock', 0) > 0 else 'Inventory levels are healthy. Consider expanding your product catalog.'}"
        )

    # Generic fallback
    return (
        f"🤖 I understand you're asking about: *\"{message}\"*\n\n"
        f"I'm tracking **{len(products)} products** in your inventory "
        f"worth **${stats.get('total_value', 0):,.2f}**.\n\n"
        f"Try asking me about:\n"
        f"• Low stock items\n"
        f"• Inventory summary\n"
        f"• Category breakdown\n"
        f"• Reorder recommendations\n"
        f"• Business performance\n\n"
        f"Or type **'help'** to see all available commands."
    )
