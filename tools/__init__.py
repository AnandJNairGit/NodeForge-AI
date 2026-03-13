"""
Tools Package.
Provides the agent's tool layer — the "hands" that allow the LLM to interact
with the real project environment (filesystem, terminal, codebase, etc).

Usage:
    from tools import ToolRegistry, BaseTool, ToolResult

    registry = ToolRegistry()
    registry.discover_tools()
    result = registry.execute_tool("read_file", path="main.py")
"""
from tools.base_tool import BaseTool
from tools.tool_result import ToolResult
from tools.tool_registry import ToolRegistry

__all__ = ["BaseTool", "ToolResult", "ToolRegistry"]
