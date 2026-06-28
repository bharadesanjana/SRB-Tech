"""
Marketing Agent — Handles promotional content generation, caption writing, and campaign ideas.

Uses the shared GeminiService for creative copywriting; falls back to structured
templates when the API is unavailable so all functions always return valid data.
"""
from typing import Any, Dict, List
import logging

from google.adk import Agent, Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

from services.gemini_service import generate_json, is_available

logger = logging.getLogger(__name__)

marketing_agent = Agent(
    name="marketing_agent",
    description="Creates Instagram captions, hashtags, WhatsApp campaigns, and seasonal campaign ideas.",
    model="gemini-2.0-flash",
    instruction="You are a professional social media manager and creative copywriter for SRB Tech. Write engaging marketing content.",
)

_session_service = InMemorySessionService()


# ── Instagram Caption ─────────────────────────────────────────────────────────────
async def generate_instagram_caption(
    product_name: str, product_description: str
) -> Dict[str, Any]:
    """
    Generate an engaging Instagram caption for a product.

    Returns a dict with keys:
        caption           : str  — Caption text with natural emoji placements.
        suggested_hashtags: list — 5–8 relevant hashtags.
        emojis_used       : list — Main emojis included in the caption.
    """
    if is_available():
        prompt = f"""You are a professional social media manager and creative copywriter.
Write an engaging, catchy, and trendy Instagram caption for the following product:
- Product Name: {product_name}
- Product Description: {product_description}

Return a JSON object with exactly these keys:
- "caption": The caption text, including natural emoji placements.
- "suggested_hashtags": A list of 5-8 relevant hashtags.
- "emojis_used": A list of the main emojis included in the caption.
"""
        result = generate_json(prompt)
        if result:
            return result

    # Fallback
    tags = [
        "#newarrival",
        f"#{product_name.lower().replace(' ', '')}",
        "#shoplocal",
        "#retailtherapy",
        "#musthave",
    ]
    return {
        "caption": (
            f"Say hello to the all-new {product_name}! ✨ "
            f"{product_description}. "
            f"Perfect for your everyday needs. Tap the link in bio to shop now! 🛍️"
        ),
        "suggested_hashtags": tags,
        "emojis_used": ["✨", "🛍️"],
    }


# ── Hashtag Generator ──────────────────────────────────────────────────────────────
async def generate_hashtags(
    product_name: str, category: str
) -> Dict[str, Any]:
    """
    Generate relevant hashtags, categorised by style.

    Returns a dict with keys:
        hashtags    : list — 10 general hashtags.
        trending_tags: list — 5 broad, trending tags.
        niche_tags  : list — 5 specific, high-intent niche hashtags.
    """
    if is_available():
        prompt = f"""You are a social media optimisation expert.
Generate highly effective hashtags for promoting the following product:
- Product Name: {product_name}
- Product Category: {category}

Return a JSON object with exactly these keys:
- "hashtags": A list of 10 general hashtags for this product.
- "trending_tags": A list of 5 broad, trending tags related to the category.
- "niche_tags": A list of 5 specific, high-intent niche hashtags.
"""
        result = generate_json(prompt)
        if result:
            return result

    # Fallback
    clean_cat = category.lower().replace(" ", "")
    clean_name = product_name.lower().replace(" ", "")
    return {
        "hashtags": [
            f"#{clean_name}", f"#{clean_cat}", "#onlineshopping", "#instashop",
            "#retail", "#deal", "#quality", "#musthave", "#shoponline", "#instacool",
        ],
        "trending_tags": ["#trending", "#viral", "#shopping", "#shoplocal", "#sales"],
        "niche_tags": [
            f"#{clean_cat}love", f"#{clean_name}store",
            f"#best{clean_cat}", f"#buy{clean_name}", f"#{clean_cat}style",
        ],
    }


# ── WhatsApp Campaign ──────────────────────────────────────────────────────────────
async def generate_whatsapp_campaign(
    product_name: str, offer: str
) -> Dict[str, Any]:
    """
    Generate a WhatsApp promotional broadcast message.

    Returns a dict with keys:
        message                        : str — Full broadcast message with formatting.
        call_to_action                 : str — What the customer should do next.
        estimated_reading_time_seconds : int — Approximate reading duration.
    """
    if is_available():
        prompt = f"""You are a mobile marketing copywriter.
Write a friendly, high-conversion WhatsApp promotional broadcast message for our customers.
- Product Name: {product_name}
- Special Offer/Discount: {offer}

Format guidelines:
- Keep it brief, conversational, and easy to read on mobile.
- Use bolding (*text*) and emojis for visual appeal.
- Create a clear, urgent call-to-action.

Return a JSON object with exactly these keys:
- "message": The complete message text including formatting.
- "call_to_action": A short sentence instructing what the customer should do next.
- "estimated_reading_time_seconds": An integer representing reading duration.
"""
        result = generate_json(prompt)
        if result:
            return result

    # Fallback
    msg = (
        f"📢 *EXCLUSIVE OFFER FOR YOU!* 📢\n\n"
        f"Hey there! We have an amazing deal on our popular *{product_name}*. "
        f"For a limited time, get *{offer}*! 🥳\n\n"
        f"Upgrade your day with this exclusive discount. "
        f"Stocks are running fast — grab yours before they're gone! ⏱️"
    )
    return {
        "message": msg,
        "call_to_action": "Reply to this message to order directly or visit our website!",
        "estimated_reading_time_seconds": 15,
    }


# ── Campaign Idea ──────────────────────────────────────────────────────────────────
async def generate_campaign_idea(theme: str) -> Dict[str, Any]:
    """
    Generate a seasonal campaign concept based on a theme (e.g. Summer Sale, Diwali).

    Returns a dict with keys:
        campaign_name         : str  — Creative and memorable campaign name.
        tagline               : str  — Catchy slogan.
        description           : str  — Concept and goal description.
        promotional_activities: list — 3–4 event / activity ideas.
        target_audience       : str  — Key demographics to target.
    """
    if is_available():
        prompt = f"""You are a retail marketing strategist.
Develop an innovative, seasonal marketing campaign concept based on the following theme:
- Theme: {theme}

Return a JSON object with exactly these keys:
- "campaign_name": A creative and memorable name for the campaign.
- "tagline": A catchy slogan or tagline.
- "description": A paragraph describing the campaign concept and goal.
- "promotional_activities": A list of 3-4 promotional event ideas or activities.
- "target_audience": A brief description of the key demographics to target.
"""
        result = generate_json(prompt)
        if result:
            return result

    # Fallback
    return {
        "campaign_name": f"{theme} Celebration Campaign",
        "tagline": f"Celebrate this {theme} in style!",
        "description": (
            f"An exclusive promotional and engagement event built around the festive theme of {theme} "
            f"to appreciate our customer community and drive sales."
        ),
        "promotional_activities": [
            "Provide special bundle discounts on popular items",
            "Run a social media contest offering free product giveaways",
            "Send targeted email notifications with limited-time coupon codes",
            "Host a live product showcase session on Instagram or YouTube",
        ],
        "target_audience": "Existing customers and active social media followers looking for seasonal deals.",
    }


async def handle(message: str, history: List[Dict]) -> str:
    """
    Handle a marketing-related chat query.
    """
    if is_available():
        try:
            runner = Runner(
                agent=marketing_agent,
                session_service=_session_service,
                app_name="srb_tech_app",
                auto_create_session=True,
            )
            msg_content = types.Content(parts=[types.Part.from_text(text=message)])
            events = list(runner.run(user_id="user", session_id="marketing_session", new_message=msg_content))
            response_text = "".join(
                p.text for e in events if e.content and e.content.parts for p in e.content.parts if p.text
            )
            if response_text:
                return response_text.strip()
        except Exception as e:
            logger.warning("[MarketingAgent] ADK Runner execution failed: %s. Falling back.", e)

    msg = message.lower()

    if any(k in msg for k in ["instagram", "caption", "post", "social media"]):
        # Extract a product name from the message if possible
        result = await generate_instagram_caption(
            product_name="our product",
            product_description=message,
        )
        return (
            f"📸 **Instagram Caption:**\n{result['caption']}\n\n"
            f"**Hashtags:** {' '.join(result['suggested_hashtags'])}"
        )

    if any(k in msg for k in ["hashtag", "tag", "#"]):
        result = await generate_hashtags(product_name="our product", category="Retail")
        return (
            f"#️⃣ **Hashtag Pack:**\n\n"
            f"General: {' '.join(result['hashtags'])}\n"
            f"Trending: {' '.join(result['trending_tags'])}\n"
            f"Niche: {' '.join(result['niche_tags'])}"
        )

    if any(k in msg for k in ["whatsapp", "campaign", "broadcast", "message"]):
        result = await generate_whatsapp_campaign(
            product_name="our latest products", offer="up to 30% off"
        )
        return (
            f"📱 **WhatsApp Campaign:**\n\n{result['message']}\n\n"
            f"**CTA:** {result['call_to_action']}"
        )

    if any(k in msg for k in ["idea", "theme", "festival", "seasonal", "promotion"]):
        result = await generate_campaign_idea(theme=message)
        activities = "\n".join(f"  • {a}" for a in result["promotional_activities"])
        return (
            f"💡 **Campaign Idea: {result['campaign_name']}**\n\n"
            f"*\"{result['tagline']}\"*\n\n"
            f"{result['description']}\n\n"
            f"**Activities:**\n{activities}\n\n"
            f"**Target Audience:** {result['target_audience']}"
        )

    return (
        "🎯 I'm the Marketing Agent. I can help with:\n\n"
        "• Instagram captions and social media posts\n"
        "• Hashtag generation\n"
        "• WhatsApp campaign messages\n"
        "• Seasonal campaign ideas\n\n"
        "Try: *'Write an Instagram caption for our new headphones'*"
    )

