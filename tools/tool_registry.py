"""
Tool Registry Module.
Central registry that auto-discovers, registers, and provides access to all agent tools.
"""
import logging
from typing import Dict, List, Any, Optional

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

logger = logging.getLogger(__name__)


class ToolRegistry:
    """
    Central registry for all agent tools.

    Provides:
        - Manual registration via register()
        - Auto-discovery of all tools from sub-packages via discover_tools()
        - Lookup by name via get_tool()
        - Schema export for LLM function-calling via get_all_schemas()
    """

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """
        Register a single tool instance.

        Args:
            tool: An instance of a BaseTool subclass.

        Raises:
            ValueError: If a tool with the same name is already registered.
        """
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered.")
        self._tools[tool.name] = tool
        logger.info(f"Registered tool: {tool.name}")

    def get_tool(self, name: str) -> Optional[BaseTool]:
        """
        Get a tool by its name.

        Args:
            name: The unique tool name.

        Returns:
            The tool instance, or None if not found.
        """
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """Return a list of all registered tool names."""
        return list(self._tools.keys())

    def get_all_schemas(self) -> List[Dict[str, Any]]:
        """
        Export all registered tool schemas for LLM tool-calling.

        Returns:
            List of function schemas compatible with Ollama / local LLMs.
        """
        return [tool.to_schema() for tool in self._tools.values()]

    def execute_tool(self, name: str, **kwargs) -> ToolResult:
        """
        Look up a tool by name and execute it.

        Args:
            name: The unique tool name.
            **kwargs: Arguments to pass to the tool.

        Returns:
            ToolResult from the tool execution.
        """
        tool = self.get_tool(name)
        if tool is None:
            return ToolResult.fail(f"Unknown tool: '{name}'")
        return tool.run(**kwargs)

    def discover_tools(self) -> None:
        """
        Auto-discover and register all tool classes from the tools sub-packages.

        Scans: filesystem, search, execution, code, project, rag
        """
        # Import all tool modules — each module defines one tool class
        from tools.filesystem.read_file import ReadFileTool
        from tools.filesystem.read_file_range import ReadFileRangeTool
        from tools.filesystem.create_file import CreateFileTool
        from tools.filesystem.edit_file import EditFileTool
        from tools.filesystem.list_files import ListFilesTool
        from tools.search.search_code import SearchCodeTool
        from tools.search.find_symbol import FindSymbolTool
        from tools.search.web_search import WebSearchTool
        from tools.search.read_webpage import ReadWebpageTool
        from tools.execution.run_command import RunCommandTool
        from tools.execution.install_package import InstallPackageTool
        from tools.code.apply_patch import ApplyPatchTool
        from tools.project.index_project import IndexProjectTool
        from tools.project.retrieve_context import RetrieveContextTool
        from tools.rag.retrieve_framework_docs import RetrieveFrameworkDocsTool
        from tools.rag.retrieve_project_context import RetrieveProjectContextTool
        from tools.rag.retrieve_code_patterns import RetrieveCodePatternsTool

        tool_classes = [
            ReadFileTool,
            ReadFileRangeTool,
            CreateFileTool,
            EditFileTool,
            ListFilesTool,
            SearchCodeTool,
            FindSymbolTool,
            WebSearchTool,
            ReadWebpageTool,
            RunCommandTool,
            InstallPackageTool,
            ApplyPatchTool,
            IndexProjectTool,
            RetrieveContextTool,
            RetrieveFrameworkDocsTool,
            RetrieveProjectContextTool,
            RetrieveCodePatternsTool,
        ]

        for tool_cls in tool_classes:
            try:
                tool_instance = tool_cls()
                self.register(tool_instance)
            except Exception as e:
                logger.error(f"Failed to register tool {tool_cls.__name__}: {e}")

        logger.info(f"Tool discovery complete. {len(self._tools)} tools registered.")

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __repr__(self) -> str:
        return f"<ToolRegistry: {len(self._tools)} tools>"
