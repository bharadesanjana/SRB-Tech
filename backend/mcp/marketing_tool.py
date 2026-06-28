"""
Marketing MCP Tool — Registered with the SRB Tech MCP server.

Tool:
  generate_marketing_content — Generate platform-specific marketing copy.

Supports four content types in a single tool (reduces registered tool count
while staying composable):
  - instagram_caption   → caption + hashtags
  - hashtags            → hashtag pack (general / trending / niche)
  - whatsapp_campaign   → broadcast message + CTA
  - campaign_idea       → creative campaign concept

Delegates to the existing marketing_agent functions (no business logic duplication).
"""

import logging
from typing import Any, Dict

from mcp.mcp_server import MCPTool
from agents.marketing_agent import (
    generate_instagram_caption,
    generate_hashtags,
    generate_whatsapp_campaign,
    generate_campaign_idea,
)

logger = logging.getLogger(__name__)

# Supported content type values
_CONTENT_TYPES = frozenset({
    "instagram_caption",
    "hashtags",
    "whatsapp_campaign",
    "campaign_idea",
})


class GenerateMarketingContentTool(MCPTool):
    """
    MCP Tool: generate_marketing_content

    Generate retail marketing content for social media, messaging apps,
    and campaign planning. Delegates to the Marketing Agent functions.
    """

    name        = "generate_marketing_content"
    description = (
        "Generate marketing content for a retail product or campaign. "
        "Supported content_type values: "
        "'instagram_caption' (post caption + hashtags), "
        "'hashtags' (hashtag pack), "
        "'whatsapp_campaign' (broadcast message), "
        "'campaign_idea' (seasonal campaign concept)."
    )
    input_schema = {
        "type"      : "object",
        "properties": {
            "content_type": {
                "type"       : "string",
                "enum"       : list(_CONTENT_TYPES),
                "description": "The type of marketing content to generate.",
            },
            "product_name": {
                "type"       : "string",
                "description": "Name of the product to feature. Used by all content types.",
                "default"    : "our product",
            },
            "product_description": {
                "type"       : "string",
                "description": "Short product description (optional). Improves content quality.",
                "default"    : "",
            },
            "category": {
                "type"       : "string",
                "description": "Product category (used for hashtag generation). Default: 'Retail'.",
                "default"    : "Retail",
            },
            "offer": {
                "type"       : "string",
                "description": "Special offer or discount string (used for WhatsApp campaigns, e.g. '20% off').",
                "default"    : "exclusive offer",
            },
            "theme": {
                "type"       : "string",
                "description": "Campaign theme (used for campaign_idea, e.g. 'Diwali Sale', 'Summer'). "
                               "Falls back to product_name if not provided.",
                "default"    : "",
            },
        },
        "required": ["content_type"],
    }

    async def call(self, params: Dict[str, Any]) -> Dict[str, Any]:
        content_type        = params.get("content_type", "").strip()
        product_name        = params.get("product_name", "our product").strip()
        product_description = params.get("product_description", "").strip()
        category            = params.get("category", "Retail").strip()
        offer               = params.get("offer", "exclusive offer").strip()
        theme               = params.get("theme", "").strip() or product_name

        logger.info(
            "[MarketingTool:generate_marketing_content] content_type=%r product=%r",
            content_type, product_name,
        )

        if content_type not in _CONTENT_TYPES:
            return {
                "error"         : True,
                "message"       : (
                    f"Unknown content_type '{content_type}'. "
                    f"Valid values: {sorted(_CONTENT_TYPES)}"
                ),
                "content_type"  : content_type,
                "supported_types": sorted(_CONTENT_TYPES),
            }

        try:
            if content_type == "instagram_caption":
                result = await generate_instagram_caption(
                    product_name=product_name,
                    product_description=product_description or f"A great {category} product",
                )
                return {
                    "success"     : True,
                    "content_type": content_type,
                    "product_name": product_name,
                    **result,
                }

            if content_type == "hashtags":
                result = await generate_hashtags(
                    product_name=product_name,
                    category=category,
                )
                return {
                    "success"     : True,
                    "content_type": content_type,
                    "product_name": product_name,
                    **result,
                }

            if content_type == "whatsapp_campaign":
                result = await generate_whatsapp_campaign(
                    product_name=product_name,
                    offer=offer,
                )
                return {
                    "success"     : True,
                    "content_type": content_type,
                    "product_name": product_name,
                    **result,
                }

            if content_type == "campaign_idea":
                result = await generate_campaign_idea(theme=theme)
                return {
                    "success"     : True,
                    "content_type": content_type,
                    "theme"       : theme,
                    **result,
                }

        except Exception as exc:
            logger.error(
                "[MarketingTool:generate_marketing_content] Failed for type=%r: %s",
                content_type, exc,
            )
            return {
                "error"       : True,
                "message"     : str(exc),
                "content_type": content_type,
            }
