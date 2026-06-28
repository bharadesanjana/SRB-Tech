"""
MCP Server — Model Context Protocol tool registry for SRB Tech.

Architecture
────────────
This is a lightweight, in-process MCP implementation designed to be
compatible with the Google Agent Development Kit (ADK) tool contract.

Tool contract (mirrors google.adk.tools.BaseTool):
  • name         : str          — unique snake_case identifier
  • description  : str          — what this tool does (shown to LLM)
  • input_schema : dict         — JSON Schema for the tool's parameters
  • call(params) : async dict   — execute the tool; always returns a dict

Registry API (used by orchestrator and agents):
  register_tool(tool_instance)           — add a tool to the server
  get_tool(name)          -> MCPTool     — look up by name
  list_tools()            -> list[dict]  — ADK-compatible tool manifest
  call_tool(name, params) -> dict        — invoke + structured error handling

ADK migration path:
  When migrating to the real google.adk SDK:
    1. Replace MCPTool base class with google.adk.tools.BaseTool
    2. Replace SRBMCPServer with google.adk.tools.ToolRegistry
    3. All existing tool implementations stay identical
"""

import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ── Base Tool (ADK-compatible contract) ───────────────────────────────────────────
class MCPTool(ABC):
    """
    Abstract base class for all SRB Tech MCP tools.

    Subclass this to create a new tool. The class attributes define the
    tool's identity and schema; `call()` contains the implementation.

    ADK migration note:
        This class mirrors the interface of google.adk.tools.BaseTool.
        To migrate, replace `MCPTool` with `BaseTool` and update imports.
    """

    # Subclasses MUST set these
    name        : str = ""
    description : str = ""
    input_schema: dict = {}   # JSON Schema for params

    @abstractmethod
    async def call(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the tool with the given parameters.

        Always returns a dict. On error, return:
            {"error": True, "message": "<reason>", "tool": self.name}
        """

    def to_adk_manifest(self) -> Dict[str, Any]:
        """
        Return an ADK-compatible tool manifest dict.

        In the real google.adk SDK, BaseTool.to_dict() serves this role.
        """
        return {
            "name"       : self.name,
            "description": self.description,
            "parameters" : self.input_schema,
        }


# ── MCP Server (tool registry) ────────────────────────────────────────────────────
class SRBMCPServer:
    """
    In-process MCP tool server / registry.

    Holds a collection of MCPTool instances and exposes a clean API for
    the Orchestrator and specialist agents to invoke tools by name.

    ADK migration note:
        Replace with google.adk.tools.ToolRegistry or a real MCP transport
        (e.g. stdio / HTTP) when ready.
    """

    def __init__(self, name: str = "srb_tech_mcp"):
        self._name  : str                  = name
        self._tools : Dict[str, MCPTool]  = {}
        logger.info("[MCPServer] '%s' initialised.", self._name)

    # ── Registration ──────────────────────────────────────────────────────────
    def register_tool(self, tool: MCPTool) -> None:
        """Register a tool. Raises ValueError on duplicate name."""
        if not tool.name:
            raise ValueError(f"Tool {type(tool).__name__} has no name set.")
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered.")
        self._tools[tool.name] = tool
        logger.info("[MCPServer] Tool registered: '%s'", tool.name)

    # ── Lookup ────────────────────────────────────────────────────────────────
    def get_tool(self, name: str) -> Optional[MCPTool]:
        """Return a registered tool by name, or None if not found."""
        return self._tools.get(name)

    def has_tool(self, name: str) -> bool:
        return name in self._tools

    # ── Manifest ──────────────────────────────────────────────────────────────
    def list_tools(self) -> List[Dict[str, Any]]:
        """Return the full ADK-compatible tool manifest list."""
        return [t.to_adk_manifest() for t in self._tools.values()]

    # ── Invocation ────────────────────────────────────────────────────────────
    async def call_tool(
        self,
        name  : str,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Invoke a registered tool by name.

        Wraps execution with:
          - Tool existence check
          - Parameter presence logging
          - Timing instrumentation
          - Structured error response (never raises to caller)

        Returns:
            Tool result dict, or {"error": True, "message": ..., "tool": name}
        """
        tool = self._tools.get(name)
        if tool is None:
            logger.warning("[MCPServer] Unknown tool: '%s'", name)
            return {
                "error"  : True,
                "message": f"Tool '{name}' is not registered.",
                "tool"   : name,
            }

        t0 = time.monotonic()
        logger.info("[MCPServer] Calling tool='%s' params=%s", name, list(params.keys()))

        try:
            result = await tool.call(params)
            duration_ms = int((time.monotonic() - t0) * 1000)
            logger.info(
                "[MCPServer] Tool='%s' completed in %dms.", name, duration_ms
            )
            if isinstance(result, dict):
                result.setdefault("tool", name)
                result.setdefault("duration_ms", duration_ms)
            return result
        except Exception as exc:
            duration_ms = int((time.monotonic() - t0) * 1000)
            logger.error(
                "[MCPServer] Tool='%s' raised %s: %s (after %dms)",
                name, type(exc).__name__, exc, duration_ms,
                exc_info=True,
            )
            return {
                "error"      : True,
                "message"    : f"Tool '{name}' failed: {exc}",
                "tool"       : name,
                "duration_ms": duration_ms,
            }

    # ── Introspection ─────────────────────────────────────────────────────────
    def __repr__(self) -> str:
        tool_names = list(self._tools.keys())
        return f"SRBMCPServer(name='{self._name}', tools={tool_names})"


# ── Singleton server + convenience helpers ────────────────────────────────────────
#
#  One server instance is created here. Tools are registered by their
#  own modules (inventory_tool.py, marketing_tool.py, product_tool.py)
#  and wired together in this file's `_bootstrap()` call below.
#
server = SRBMCPServer(name="srb_tech_mcp")


def _bootstrap() -> None:
    """Import and register all tools. Called once at module load time."""
    from mcp.inventory_tool import GetProductsTool, GetLowStockProductsTool
    from mcp.marketing_tool import GenerateMarketingContentTool
    from mcp.product_tool   import GenerateProductDescriptionTool

    for tool in [
        GetProductsTool(),
        GetLowStockProductsTool(),
        GenerateMarketingContentTool(),
        GenerateProductDescriptionTool(),
    ]:
        server.register_tool(tool)


_bootstrap()


# ── Public shorthand API used by agents ───────────────────────────────────────────
async def call_tool(name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Module-level shorthand: call a tool on the singleton server."""
    return await server.call_tool(name, params)


def list_tools() -> List[Dict[str, Any]]:
    """Module-level shorthand: get the full tool manifest."""
    return server.list_tools()


def get_tool(name: str) -> Optional[MCPTool]:
    """Module-level shorthand: look up a tool by name."""
    return server.get_tool(name)
