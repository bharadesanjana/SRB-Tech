"""
Inventory MCP Tools — Registered with the SRB Tech MCP server.

Tools:
  get_products           — Return the full product catalogue with optional filters.
  get_low_stock_products — Return products at or below a stock threshold.

Each tool calls the existing product_service (single source of truth for DB access)
and returns clean, structured JSON that any agent or LLM can consume directly.

ADK migration path:
  Replace `MCPTool` with `google.adk.tools.BaseTool`.
  The `call()` implementations stay identical.
"""

import logging
from typing import Any, Dict

from mcp.mcp_server import MCPTool
from services.product_service import get_all_products, get_product_stats

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────────
# Tool 1: get_products
# ─────────────────────────────────────────────────────────────────────────────────
class GetProductsTool(MCPTool):
    """
    MCP Tool: get_products

    Retrieve the full product catalogue with optional search and category filters.
    Returns inventory statistics alongside the product list.
    """

    name        = "get_products"
    description = (
        "Retrieve all products from the SRB Tech inventory. "
        "Supports optional filtering by search query (name/category substring) "
        "and category name. Also returns aggregate inventory stats."
    )
    input_schema = {
        "type"      : "object",
        "properties": {
            "search"  : {
                "type"       : "string",
                "description": "Optional substring to filter by product name or category.",
                "default"    : "",
            },
            "category": {
                "type"       : "string",
                "description": "Optional exact category name to filter by (e.g. 'Electronics', 'Clothing').",
                "default"    : "",
            },
        },
        "required": [],
    }

    async def call(self, params: Dict[str, Any]) -> Dict[str, Any]:
        search   = params.get("search",   "").strip() or None
        category = params.get("category", "").strip() or None

        logger.info(
            "[InventoryTool:get_products] search=%r category=%r",
            search, category,
        )

        try:
            products = await get_all_products(search=search, category=category)
            stats    = await get_product_stats()

            return {
                "success"   : True,
                "stats"     : stats,
                "products"  : products,
                "count"     : len(products),
                "filters"   : {"search": search, "category": category},
            }
        except Exception as exc:
            logger.error("[InventoryTool:get_products] Failed: %s", exc)
            return {
                "success": False,
                "error"  : True,
                "message": str(exc),
                "products": [],
                "count"  : 0,
            }


# ─────────────────────────────────────────────────────────────────────────────────
# Tool 2: get_low_stock_products
# ─────────────────────────────────────────────────────────────────────────────────
class GetLowStockProductsTool(MCPTool):
    """
    MCP Tool: get_low_stock_products

    Return all products at or below a stock threshold with reorder suggestions.
    Default threshold is 10 units (platform standard for "low stock").
    """

    name        = "get_low_stock_products"
    description = (
        "Identify products that are running low or are out of stock. "
        "Returns each product with its current stock level, status label, "
        "and a suggested reorder quantity. "
        "The default alert threshold is 10 units."
    )
    input_schema = {
        "type"      : "object",
        "properties": {
            "threshold": {
                "type"       : "integer",
                "description": "Stock level at or below which a product is considered low. Default: 10.",
                "default"    : 10,
                "minimum"    : 0,
            },
        },
        "required": [],
    }

    async def call(self, params: Dict[str, Any]) -> Dict[str, Any]:
        threshold = int(params.get("threshold", 10))
        threshold = max(0, threshold)   # guard against negative input

        logger.info(
            "[InventoryTool:get_low_stock_products] threshold=%d", threshold
        )

        try:
            all_products = await get_all_products()
            low          = [p for p in all_products if p["stock"] <= threshold]

            enriched = []
            for p in sorted(low, key=lambda x: x["stock"]):
                status        = "out_of_stock" if p["stock"] == 0 else "low_stock"
                reorder_qty   = max(50 - p["stock"], 10)
                enriched.append({
                    **p,
                    "status"         : status,
                    "reorder_qty"    : reorder_qty,
                    "urgency"        : "critical" if p["stock"] == 0 else "high",
                })

            return {
                "success"        : True,
                "threshold"      : threshold,
                "low_stock_count": len(enriched),
                "products"       : enriched,
                "has_alerts"     : len(enriched) > 0,
            }
        except Exception as exc:
            logger.error("[InventoryTool:get_low_stock_products] Failed: %s", exc)
            return {
                "success"        : False,
                "error"          : True,
                "message"        : str(exc),
                "products"       : [],
                "low_stock_count": 0,
                "has_alerts"     : False,
            }
