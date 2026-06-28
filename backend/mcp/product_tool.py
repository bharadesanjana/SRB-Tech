"""
Product MCP Tool — Registered with the SRB Tech MCP server.

Tool:
  generate_product_description — Generate SEO-optimised product content.

Delegates to the existing product_agent.generate_description() function.
The same ADK-compatible JSON schema is used so an LLM can call this tool
directly by reading the manifest.
"""

import logging
from typing import Any, Dict

from mcp.mcp_server import MCPTool
from agents.product_agent import generate_description

logger = logging.getLogger(__name__)


class GenerateProductDescriptionTool(MCPTool):
    """
    MCP Tool: generate_product_description

    Generate a complete SEO-optimised product content package including:
      - Short storefront blurb
      - Full SEO-rich long description
      - Key features list
      - Target audience statement
      - Primary SEO keywords

    Delegates to product_agent.generate_description() which uses Gemini
    when available and falls back to deterministic templates.
    """

    name        = "generate_product_description"
    description = (
        "Generate SEO-optimised product descriptions, key features, target audience "
        "profile, and primary SEO keywords for a given product. "
        "Returns structured JSON content ready for use in product listings."
    )
    input_schema = {
        "type"      : "object",
        "properties": {
            "name": {
                "type"       : "string",
                "description": "The product name (required).",
            },
            "category": {
                "type"       : "string",
                "description": "Product category (e.g. 'Electronics', 'Clothing'). Default: 'Other'.",
                "default"    : "Other",
            },
            "material": {
                "type"       : "string",
                "description": "Primary material(s) the product is made from. Default: 'N/A'.",
                "default"    : "N/A",
            },
            "price": {
                "type"       : "number",
                "description": "Current selling price in USD. Default: 0.0.",
                "default"    : 0.0,
                "minimum"    : 0,
            },
            "current_description": {
                "type"       : "string",
                "description": "Existing product description to improve or expand (optional).",
                "default"    : "",
            },
        },
        "required": ["name"],
    }

    async def call(self, params: Dict[str, Any]) -> Dict[str, Any]:
        name                = params.get("name", "").strip()
        category            = params.get("category", "Other").strip()
        material            = params.get("material", "N/A").strip()
        price               = float(params.get("price", 0.0))
        current_description = params.get("current_description", "").strip()

        if not name:
            return {
                "error"  : True,
                "message": "Parameter 'name' is required and cannot be empty.",
            }

        logger.info(
            "[ProductTool:generate_product_description] name=%r category=%r price=%.2f",
            name, category, price,
        )

        try:
            result = await generate_description(
                name               =name,
                category           =category,
                material           =material,
                price              =price,
                current_description=current_description,
            )
            return {
                "success" : True,
                "product" : {"name": name, "category": category, "material": material, "price": price},
                **result,
            }
        except Exception as exc:
            logger.error(
                "[ProductTool:generate_product_description] Failed for '%s': %s",
                name, exc,
            )
            return {
                "error"  : True,
                "message": str(exc),
                "name"   : name,
            }
