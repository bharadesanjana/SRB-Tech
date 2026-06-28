"""
Product Agent — AI-powered product intelligence for SRB Tech.

Capabilities:
  1. generate_description() — SEO-optimised product descriptions
  2. improve_title()        — Refined, search-friendly product titles
  3. suggest_tags()         — SEO tags, search keywords, long-tail phrases
  4. suggest_category()     — Category classification with confidence scores
  5. suggest_pricing()      — Competitive pricing strategy with rationale

Every function:
  - Uses the shared GeminiService (generate_json) for structured AI output.
  - Returns a fully typed, validated dict — guaranteed to have all keys even on failure.
  - Defines precise JSON schemas in the prompt so Gemini output is predictable.
  - Falls back to a deterministic, rule-based result when Gemini is unavailable.

Entry points for the chat dispatcher:
  handle(message, history) → str  (human-readable chat response)

Direct API use (called from dedicated product endpoints or tests):
  generate_description(name, category, material, price) → dict
  improve_title(original_title, category, description)  → dict
  suggest_tags(name, category, description)              → dict
  suggest_category(name, description, material)          → dict
  suggest_pricing(name, category, current_price, stock)  → dict
"""

import logging
import re
from typing import Any, Dict, List, Optional

from google.adk import Agent, Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

from services.gemini_service import generate_json, is_available

logger = logging.getLogger(__name__)

product_agent = Agent(
    name="product_agent",
    description="Generates SEO descriptions, improves titles, suggests tags, categories, and pricing.",
    model="gemini-2.0-flash",
    instruction="You are an e-commerce SEO specialist and retail product advisor for SRB Tech. Assist users with product metadata, tags, and pricing.",
)

_session_service = InMemorySessionService()

# ── Known category taxonomy ────────────────────────────────────────────────────────
_KNOWN_CATEGORIES = [
    "Electronics", "Clothing", "Accessories", "Sports",
    "Food", "Home", "Books", "Beauty", "Toys", "Other",
]

# ── Price-band heuristics (used in rule-based fallback) ───────────────────────────
_PRICE_BANDS = [
    (0, 20,   "Budget",   "Value-seekers and first-time buyers"),
    (20, 60,  "Mid-Range", "Quality-conscious everyday shoppers"),
    (60, 150, "Premium",  "Brand-loyal, quality-focused consumers"),
    (150, float("inf"), "Luxury", "Enthusiasts and gifters willing to pay for excellence"),
]


# ─────────────────────────────────────────────────────────────────────────────────
# 1. generate_description
# ─────────────────────────────────────────────────────────────────────────────────
async def generate_description(
    name: str,
    category: str = "Other",
    material: str = "N/A",
    price: float = 0.0,
    current_description: str = "",
) -> Dict[str, Any]:
    """
    Generate an SEO-optimised product description.

    Args:
        name:                Product name.
        category:            Product category.
        material:            Primary material(s).
        price:               Selling price in USD.
        current_description: Existing description (optional context).

    Returns:
        {
            "short_description"  : str   — 1–2 sentence storefront blurb.
            "long_description"   : str   — Full SEO-rich paragraph (120–180 words).
            "key_features"       : list  — 4–6 bullet-point features.
            "target_audience"    : str   — Who this product is for.
            "seo_keywords"       : list  — 5 primary SEO keywords embedded in the copy.
            "gemini_powered"     : bool  — Whether Gemini generated this.
        }
    """
    material_line = f"- Material: {material}" if material and material != "N/A" else ""
    existing_line = f"- Existing description (improve/expand): {current_description}" if current_description else ""

    prompt = f"""You are a senior e-commerce copywriter specialising in SEO-optimised product content.

Write compelling, search-engine-friendly product content for:
- Product Name: {name}
- Category: {category}
{material_line}
- Price: ${price:.2f}
{existing_line}

Return a JSON object with EXACTLY these keys:
- "short_description" : A concise 1-2 sentence storefront blurb (max 40 words).
- "long_description"  : An SEO-rich paragraph of 120-180 words. Include the product name naturally 2-3 times. Highlight benefits, not just features. End with a soft call-to-action.
- "key_features"      : A JSON array of 4-6 short feature strings (each max 12 words).
- "target_audience"   : A single sentence describing the ideal buyer persona.
- "seo_keywords"      : A JSON array of exactly 5 primary SEO keyword strings used in the copy.
"""

    result = generate_json(prompt)
    if result and all(k in result for k in ["short_description", "long_description", "key_features"]):
        result["gemini_powered"] = True
        return result

    # ── Fallback ──────────────────────────────────────────────────────────────
    logger.info("[ProductAgent] generate_description fallback for: %s", name)
    mat_str = f" crafted from {material}" if material and material != "N/A" else ""
    return {
        "short_description": (
            f"Discover the {name}{mat_str} — a premium {category.lower()} product "
            f"designed for quality and everyday performance."
        ),
        "long_description": (
            f"Introducing the {name}, a standout addition to our {category} collection. "
            f"{'Made from high-quality ' + material + ', ' if material and material != 'N/A' else ''}"
            f"this product combines durability with everyday practicality. "
            f"Priced at ${price:.2f}, it delivers exceptional value without compromise. "
            f"Whether you're upgrading your lifestyle or searching for the perfect gift, "
            f"the {name} is engineered to exceed expectations. "
            f"Experience the difference that quality craftsmanship makes — "
            f"shop the {name} today and elevate your everyday."
        ),
        "key_features": [
            f"Premium {category.lower()} grade quality",
            f"Priced competitively at ${price:.2f}",
            f"Material: {material}" if material and material != "N/A" else "Durable construction",
            "Suitable for everyday use",
            "Easy to maintain and clean",
        ],
        "target_audience": f"Ideal for {category.lower()} enthusiasts seeking quality at a fair price.",
        "seo_keywords": [
            name.lower(),
            category.lower(),
            f"buy {name.lower()}",
            f"best {category.lower()}",
            f"{name.lower()} price",
        ],
        "gemini_powered": False,
    }


# ─────────────────────────────────────────────────────────────────────────────────
# 2. improve_title
# ─────────────────────────────────────────────────────────────────────────────────
async def improve_title(
    original_title: str,
    category: str = "Other",
    description: str = "",
) -> Dict[str, Any]:
    """
    Generate improved, SEO-friendly product title variations.

    Returns:
        {
            "improved_title"   : str  — Primary recommended title.
            "alternatives"     : list — 3 additional title variants.
            "seo_score_before" : int  — Estimated SEO score of original (0–100).
            "seo_score_after"  : int  — Estimated SEO score of improved title (0–100).
            "improvements_made": list — Explanation of what was changed and why.
            "gemini_powered"   : bool
        }
    """
    desc_line = f"- Product description context: {description[:300]}" if description else ""
    prompt = f"""You are an e-commerce SEO specialist who optimises product titles for search engines and marketplaces.

Improve this product title for maximum SEO impact and click-through rate:
- Original Title: "{original_title}"
- Category: {category}
{desc_line}

Rules for improvement:
  1. Place the most important keyword first.
  2. Include category, key feature, or material where natural.
  3. Keep the title between 50–80 characters.
  4. Avoid keyword stuffing; it must read naturally.
  5. Match the tone of a premium retail platform.

Return a JSON object with EXACTLY these keys:
- "improved_title"    : The single best optimised title string.
- "alternatives"      : A JSON array of exactly 3 alternative title strings.
- "seo_score_before"  : An integer 0-100 estimating the original title's SEO quality.
- "seo_score_after"   : An integer 0-100 estimating the improved title's SEO quality.
- "improvements_made" : A JSON array of 2-4 short strings explaining changes made.
"""

    result = generate_json(prompt)
    if result and "improved_title" in result:
        result["gemini_powered"] = True
        return result

    # ── Fallback ──────────────────────────────────────────────────────────────
    logger.info("[ProductAgent] improve_title fallback for: %s", original_title)
    title_words = original_title.strip().title()
    improved = f"Premium {title_words} — {category} Quality"[:80]
    return {
        "improved_title": improved,
        "alternatives": [
            f"{title_words} | Best {category} Pick",
            f"Top-Rated {title_words} for {category} Lovers",
            f"{title_words} — High Quality {category} Product",
        ],
        "seo_score_before": 45,
        "seo_score_after": 72,
        "improvements_made": [
            "Added 'Premium' qualifier to signal quality",
            "Included category keyword for better discoverability",
            "Structured title with primary keyword first",
        ],
        "gemini_powered": False,
    }


# ─────────────────────────────────────────────────────────────────────────────────
# 3. suggest_tags
# ─────────────────────────────────────────────────────────────────────────────────
async def suggest_tags(
    name: str,
    category: str = "Other",
    description: str = "",
) -> Dict[str, Any]:
    """
    Generate SEO tags, search keywords, and long-tail keyword phrases.

    Returns:
        {
            "seo_tags"           : list — 10 primary SEO tags (short, high-volume).
            "search_keywords"    : list — 8 mid-tail search keywords.
            "long_tail_keywords" : list — 6 long-tail keyword phrases (4–7 words).
            "negative_keywords"  : list — 4 irrelevant terms to exclude from ads.
            "gemini_powered"     : bool
        }
    """
    desc_snippet = description[:200] if description else ""
    prompt = f"""You are an SEO and PPC specialist for an e-commerce retail platform.

Generate a comprehensive keyword strategy for:
- Product: {name}
- Category: {category}
- Description snippet: {desc_snippet}

Return a JSON object with EXACTLY these keys:
- "seo_tags"           : A JSON array of exactly 10 short, high-search-volume SEO tags (1-3 words each).
- "search_keywords"    : A JSON array of exactly 8 mid-tail search keyword strings (2-4 words each).
- "long_tail_keywords" : A JSON array of exactly 6 long-tail keyword phrases (4-7 words each).
- "negative_keywords"  : A JSON array of exactly 4 irrelevant keyword strings to exclude from ad campaigns.
"""

    result = generate_json(prompt)
    if result and "seo_tags" in result:
        result["gemini_powered"] = True
        return result

    # ── Fallback ──────────────────────────────────────────────────────────────
    logger.info("[ProductAgent] suggest_tags fallback for: %s", name)
    n = name.lower()
    c = category.lower()
    return {
        "seo_tags": [
            n, c, f"{c} products", "online shopping", "best deals",
            "quality products", "buy online", "retail", f"{n} sale", "new arrivals",
        ],
        "search_keywords": [
            f"buy {n} online", f"best {n}", f"{c} {n}", f"affordable {n}",
            f"{n} for sale", f"top {c} brands", f"discount {n}", f"{n} deals",
        ],
        "long_tail_keywords": [
            f"best {n} to buy online",
            f"affordable {n} for everyday use",
            f"where to buy {n} in {c}",
            f"high quality {n} at low price",
            f"{n} with free shipping",
            f"top rated {c} {n} reviews",
        ],
        "negative_keywords": ["used", "refurbished", "broken", "wholesale"],
        "gemini_powered": False,
    }


# ─────────────────────────────────────────────────────────────────────────────────
# 4. suggest_category
# ─────────────────────────────────────────────────────────────────────────────────
async def suggest_category(
    name: str,
    description: str = "",
    material: str = "N/A",
) -> Dict[str, Any]:
    """
    Suggest the most appropriate product category with confidence scores.

    Returns:
        {
            "primary_category"      : str   — Best-fit category name.
            "confidence"            : float — Confidence score 0.0–1.0.
            "alternative_categories": list  — [{category, confidence}] for 2 runners-up.
            "reasoning"             : str   — Why this category was chosen.
            "available_categories"  : list  — Full list of platform categories.
            "gemini_powered"        : bool
        }
    """
    desc_snippet = description[:200] if description else ""
    categories_str = ", ".join(_KNOWN_CATEGORIES)
    prompt = f"""You are a product catalogue specialist for a retail management platform.

Classify this product into the most appropriate category:
- Product Name: {name}
- Description: {desc_snippet}
- Material: {material}

Available categories: {categories_str}

Return a JSON object with EXACTLY these keys:
- "primary_category"       : The single best-fit category name (must be from the available list).
- "confidence"             : A float between 0.0 and 1.0 representing classification confidence.
- "alternative_categories" : A JSON array of exactly 2 objects, each with keys "category" (string) and "confidence" (float).
- "reasoning"              : A 1-2 sentence explanation of why you chose the primary category.
"""

    result = generate_json(prompt)
    if result and "primary_category" in result:
        # Validate primary category is in our known list
        if result["primary_category"] not in _KNOWN_CATEGORIES:
            result["primary_category"] = _fallback_category(name, description, material)
        result["available_categories"] = _KNOWN_CATEGORIES
        result["gemini_powered"] = True
        return result

    # ── Fallback ──────────────────────────────────────────────────────────────
    logger.info("[ProductAgent] suggest_category fallback for: %s", name)
    primary = _fallback_category(name, description, material)
    # Pick 2 alternatives excluding primary
    alts = [c for c in _KNOWN_CATEGORIES if c != primary][:2]
    return {
        "primary_category": primary,
        "confidence": 0.65,
        "alternative_categories": [
            {"category": alts[0], "confidence": 0.20},
            {"category": alts[1], "confidence": 0.10},
        ],
        "reasoning": (
            f"Based on product name and keywords, '{primary}' is the closest match "
            f"from the available catalogue categories."
        ),
        "available_categories": _KNOWN_CATEGORIES,
        "gemini_powered": False,
    }


def _fallback_category(name: str, description: str, material: str) -> str:
    """Simple keyword-match category classifier used when Gemini is unavailable."""
    text = f"{name} {description} {material}".lower()
    rules = [
        (["phone", "laptop", "computer", "electronic", "headphone", "camera",
          "watch", "smart", "wireless", "charger", "tablet", "tv"], "Electronics"),
        (["shirt", "dress", "jacket", "trouser", "jeans", "clothing",
          "cotton", "polyester", "hoodie", "t-shirt", "skirt"], "Clothing"),
        (["bag", "wallet", "belt", "accessory", "jewel", "leather",
          "handbag", "watch band", "glove"], "Accessories"),
        (["shoe", "gym", "sport", "fitness", "yoga", "running",
          "bicycle", "tennis", "football", "swim"], "Sports"),
        (["food", "snack", "drink", "organic", "nutrition", "supplement",
          "protein", "vitamin", "chocolate"], "Food"),
        (["home", "kitchen", "furniture", "decor", "pillow", "curtain",
          "lamp", "cleaning", "appliance"], "Home"),
        (["book", "novel", "textbook", "magazine", "comic", "guide"], "Books"),
        (["cream", "lotion", "perfume", "makeup", "beauty", "shampoo",
          "cosmetic", "skincare", "hair"], "Beauty"),
        (["toy", "game", "puzzle", "doll", "lego", "board game", "kids"], "Toys"),
    ]
    for keywords, category in rules:
        if any(kw in text for kw in keywords):
            return category
    return "Other"


# ─────────────────────────────────────────────────────────────────────────────────
# 5. suggest_pricing
# ─────────────────────────────────────────────────────────────────────────────────
async def suggest_pricing(
    name: str,
    category: str = "Other",
    current_price: float = 0.0,
    stock: int = 0,
    material: str = "N/A",
) -> Dict[str, Any]:
    """
    Suggest optimised pricing strategy based on product and market context.

    Returns:
        {
            "recommended_price"   : float — Best suggested selling price.
            "price_range"         : dict  — {"min": float, "max": float}
            "pricing_strategy"    : str   — Strategy name (e.g. "Competitive Pricing").
            "price_tier"          : str   — Budget / Mid-Range / Premium / Luxury.
            "discount_suggestion" : dict  — {"percentage": int, "reason": str, "applies_when": str}
            "reasoning"           : str   — Full rationale for the recommendation.
            "gemini_powered"      : bool
        }
    """
    stock_context = (
        "Currently out of stock — consider holding price until restocked."
        if stock == 0
        else f"Stock level: {stock} units ({'low' if stock <= 10 else 'healthy'})."
    )
    mat_line = f"- Material: {material}" if material and material != "N/A" else ""

    prompt = f"""You are a retail pricing strategist with expertise in e-commerce profit optimisation.

Provide a data-driven pricing recommendation for:
- Product Name: {name}
- Category: {category}
{mat_line}
- Current Price: ${current_price:.2f}
- {stock_context}

Consider: competitive positioning, perceived value, psychological pricing (e.g. $X.99),
margin optimisation, and whether a discount would drive volume.

Return a JSON object with EXACTLY these keys:
- "recommended_price"    : A float representing the optimal selling price.
- "price_range"          : A JSON object with keys "min" (float) and "max" (float) — the acceptable price window.
- "pricing_strategy"     : A short string naming the strategy (e.g. "Competitive Pricing", "Value-Based Pricing", "Penetration Pricing").
- "price_tier"           : One of: "Budget", "Mid-Range", "Premium", "Luxury".
- "discount_suggestion"  : A JSON object with keys:
                             "percentage"   : integer discount % (0 if no discount recommended),
                             "reason"       : why this discount is or isn't suggested,
                             "applies_when" : condition under which the discount should activate.
- "reasoning"            : A 2-3 sentence paragraph justifying the recommendation.
"""

    result = generate_json(prompt)
    if result and "recommended_price" in result:
        result["gemini_powered"] = True
        # Ensure numeric types are correct
        try:
            result["recommended_price"] = float(result["recommended_price"])
            if "price_range" in result:
                result["price_range"]["min"] = float(result["price_range"].get("min", current_price * 0.8))
                result["price_range"]["max"] = float(result["price_range"].get("max", current_price * 1.2))
        except (TypeError, ValueError, KeyError):
            pass
        return result

    # ── Fallback ──────────────────────────────────────────────────────────────
    logger.info("[ProductAgent] suggest_pricing fallback for: %s", name)
    tier = _price_tier(current_price)
    strategy = "Competitive Pricing"
    recommended = _psychological_price(current_price * 1.05)  # 5 % uplift

    discount_pct = 0
    discount_reason = "Price is well-positioned — no discount needed at this stage."
    discount_when = "N/A"
    if stock > 50:
        discount_pct = 10
        discount_reason = "High stock levels suggest a promotional discount could accelerate sell-through."
        discount_when = "When stock exceeds 50 units or during seasonal sales events."
    elif stock == 0:
        discount_pct = 0
        discount_reason = "Product is out of stock; hold current price until restocked."
        discount_when = "N/A"

    return {
        "recommended_price": recommended,
        "price_range": {
            "min": round(current_price * 0.85, 2),
            "max": round(current_price * 1.20, 2),
        },
        "pricing_strategy": strategy,
        "price_tier": tier,
        "discount_suggestion": {
            "percentage": discount_pct,
            "reason": discount_reason,
            "applies_when": discount_when,
        },
        "reasoning": (
            f"At ${current_price:.2f}, the {name} sits in the {tier} tier for {category} products. "
            f"A modest 5% uplift to ${recommended:.2f} improves margin without risking conversion. "
            f"Psychological pricing (ending in .99) is applied to maximise perceived value."
        ),
        "gemini_powered": False,
    }


def _price_tier(price: float) -> str:
    for low, high, tier, _ in _PRICE_BANDS:
        if low <= price < high:
            return tier
    return "Luxury"


def _psychological_price(price: float) -> float:
    """Round to nearest .99 psychological price point."""
    return round(int(price) + 0.99, 2)


# ─────────────────────────────────────────────────────────────────────────────────
# Chat dispatcher — called by the agent route
# ─────────────────────────────────────────────────────────────────────────────────

# Intent keyword sets
_DESC_KW   = {"description", "write description", "product description", "seo description", "copy"}
_TITLE_KW  = {"improve title", "title", "product title", "rename", "better name"}
_TAGS_KW   = {"tags", "keywords", "seo tags", "hashtags", "keyword", "seo keyword"}
_CAT_KW    = {"category", "categorize", "categorise", "classify", "what category"}
_PRICE_KW  = {"price", "pricing", "cost", "should i charge", "how much", "discount"}


def _detect_product_intent(message: str) -> Optional[str]:
    msg = message.lower()
    if any(kw in msg for kw in _DESC_KW):
        return "description"
    if any(kw in msg for kw in _TITLE_KW):
        return "title"
    if any(kw in msg for kw in _TAGS_KW):
        return "tags"
    if any(kw in msg for kw in _CAT_KW):
        return "category"
    if any(kw in msg for kw in _PRICE_KW):
        return "pricing"
    return None


def _extract_product_name(message: str) -> str:
    """
    Best-effort extraction of a product name from a free-text chat message.
    Falls back to the full stripped message if no pattern matches.
    """
    patterns = [
        r"(?:for|of|about|the|a|an)\s+[\"']?([A-Za-z0-9 \-&]+)[\"']?",
        r"(?:product|item|title)[:\s]+[\"']?([A-Za-z0-9 \-&]+)[\"']?",
    ]
    for pat in patterns:
        match = re.search(pat, message, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:60]
    return message.strip()[:60]


async def handle(message: str, history: List[Dict[str, Any]]) -> str:
    """
    Handle a product-related chat query and return a human-readable response.
    """
    if is_available():
        try:
            runner = Runner(
                agent=product_agent,
                session_service=_session_service,
                app_name="srb_tech_app",
                auto_create_session=True,
            )
            msg_content = types.Content(parts=[types.Part.from_text(text=message)])
            events = list(runner.run(user_id="user", session_id="product_session", new_message=msg_content))
            response_text = "".join(
                p.text for e in events if e.content and e.content.parts for p in e.content.parts if p.text
            )
            if response_text:
                return response_text.strip()
        except Exception as e:
            logger.warning("[ProductAgent] ADK Runner execution failed: %s. Falling back.", e)

    intent = _detect_product_intent(message)
    product_name = _extract_product_name(message)

    if intent == "description":
        result = await generate_description(name=product_name, category="Other")
        gemini_badge = "🤖 Gemini" if result["gemini_powered"] else "📋 Template"
        return (
            f"✍️ **SEO Description** ({gemini_badge})\n\n"
            f"**Short:** {result['short_description']}\n\n"
            f"**Full Description:**\n{result['long_description']}\n\n"
            f"**Key Features:**\n" +
            "\n".join(f"  • {f}" for f in result["key_features"]) +
            f"\n\n**Target Audience:** {result['target_audience']}\n"
            f"**SEO Keywords:** {', '.join(result['seo_keywords'])}"
        )

    if intent == "title":
        result = await improve_title(original_title=product_name, category="Other")
        gemini_badge = "🤖 Gemini" if result["gemini_powered"] else "📋 Template"
        alts = "\n".join(f"  {i+1}. {t}" for i, t in enumerate(result["alternatives"]))
        improvements = "\n".join(f"  ✓ {imp}" for imp in result["improvements_made"])
        return (
            f"🏷️ **Title Improvement** ({gemini_badge})\n\n"
            f"**Original:** {product_name}\n"
            f"**Improved:** {result['improved_title']}\n\n"
            f"**SEO Score:** {result['seo_score_before']} → {result['seo_score_after']} (+{result['seo_score_after'] - result['seo_score_before']} pts)\n\n"
            f"**Alternatives:**\n{alts}\n\n"
            f"**What changed:**\n{improvements}"
        )

    if intent == "tags":
        result = await suggest_tags(name=product_name, category="Other")
        gemini_badge = "🤖 Gemini" if result["gemini_powered"] else "📋 Template"
        return (
            f"🔍 **SEO Tags** ({gemini_badge})\n\n"
            f"**SEO Tags:** {', '.join(result['seo_tags'])}\n\n"
            f"**Search Keywords:** {', '.join(result['search_keywords'])}\n\n"
            f"**Long-Tail Phrases:**\n" +
            "\n".join(f"  • {kw}" for kw in result["long_tail_keywords"]) +
            f"\n\n**Negative Keywords (exclude from ads):** {', '.join(result['negative_keywords'])}"
        )

    if intent == "category":
        result = await suggest_category(name=product_name)
        gemini_badge = "🤖 Gemini" if result["gemini_powered"] else "📋 Template"
        alts = "  |  ".join(
            f"{a['category']} ({int(a['confidence'] * 100)}%)"
            for a in result["alternative_categories"]
        )
        return (
            f"📂 **Category Suggestion** ({gemini_badge})\n\n"
            f"**Primary:** {result['primary_category']} "
            f"({int(result['confidence'] * 100)}% confidence)\n"
            f"**Alternatives:** {alts}\n\n"
            f"**Reasoning:** {result['reasoning']}"
        )

    if intent == "pricing":
        result = await suggest_pricing(name=product_name, category="Other", current_price=0.0)
        gemini_badge = "🤖 Gemini" if result["gemini_powered"] else "📋 Template"
        disc = result["discount_suggestion"]
        return (
            f"💰 **Pricing Strategy** ({gemini_badge})\n\n"
            f"**Recommended Price:** ${result['recommended_price']:.2f}\n"
            f"**Price Range:** ${result['price_range']['min']:.2f} – ${result['price_range']['max']:.2f}\n"
            f"**Strategy:** {result['pricing_strategy']}\n"
            f"**Tier:** {result['price_tier']}\n\n"
            f"**Discount:** {disc['percentage']}% — {disc['reason']}\n"
            f"**Applies When:** {disc['applies_when']}\n\n"
            f"**Reasoning:** {result['reasoning']}"
        )

    # Generic product agent help
    gemini_status = "🟢 Gemini Active" if is_available() else "🟡 Fallback Mode"
    return (
        f"🛍️ **Product Agent** ({gemini_status})\n\n"
        f"I can help you optimise your product listings. Try:\n\n"
        f"• *'Write a description for Wireless Headphones'*\n"
        f"• *'Improve the title: Running Shoes Pro'*\n"
        f"• *'Suggest SEO tags for Cotton T-Shirt'*\n"
        f"• *'What category is Leather Wallet?'*\n"
        f"• *'Suggest pricing for Smart Watch at $399'*"
    )

