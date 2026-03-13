"""
Base Tool Module.
Abstract base class that all agent tools must inherit from.
"""
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from tools.tool_result import ToolResult

# Schema format follows the standard tool-calling JSON Schema
# used by Ollama, OpenAI, and most LLM providers.
# Compatible with Ollama + Qwen 2.5 Coder Instruct 7B.

logger = logging.getLogger(__name__)


class BaseTool(ABC):
    """
    Abstract base class for all agent tools.

    Every tool must define:
        - name: unique identifier (e.g. "read_file")
        - description: what the tool does (shown to the LLM)
        - parameters: list of parameter definitions
        - execute(**kwargs): the actual implementation
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique tool name used by the LLM to call this tool."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description shown to the LLM."""
        ...

    @property
    @abstractmethod
    def parameters(self) -> List[Dict[str, Any]]:
        """
        Parameter definitions for this tool.

        Each parameter is a dict with:
            - name (str): parameter name
            - type (str): "string", "integer", "boolean", "array", "object"
            - description (str): what the parameter does
            - required (bool): whether the parameter is mandatory
            - default (Any, optional): default value if not required
        
        Example:
            [
                {"name": "path", "type": "string", "description": "File path", "required": True},
                {"name": "encoding", "type": "string", "description": "File encoding", "required": False, "default": "utf-8"},
            ]
        """
        ...

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """
        Execute the tool with the given keyword arguments.

        Args:
            **kwargs: Arguments matching the parameter definitions.

        Returns:
            ToolResult: Standardized result of the execution.
        """
        ...

    def validate_params(self, **kwargs) -> Optional[str]:
        """
        Validate that all required parameters are provided.

        Returns:
            Error message string if validation fails, None if valid.
        """
        for param in self.parameters:
            if param.get("required", False) and param["name"] not in kwargs:
                return f"Missing required parameter: '{param['name']}'"
        return None

    def to_schema(self) -> Dict[str, Any]:
        """
        Export this tool's metadata as a function-calling schema.

        The format follows the standard JSON Schema convention used by
        Ollama, OpenAI, and most LLM providers for tool/function calling.

        Returns:
            dict: JSON-serializable schema for LLM tool calling.
        """
        # Build JSON Schema properties from parameter definitions
        properties = {}
        required_params = []

        for param in self.parameters:
            prop: Dict[str, Any] = {
                "type": param["type"],
                "description": param.get("description", ""),
            }
            if "default" in param:
                prop["default"] = param["default"]
            if "enum" in param:
                prop["enum"] = param["enum"]
            properties[param["name"]] = prop

            if param.get("required", False):
                required_params.append(param["name"])

        schema = {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                },
            },
        }
        if required_params:
            schema["function"]["parameters"]["required"] = required_params

        return schema

    def run(self, **kwargs) -> ToolResult:
        """
        Validate parameters and execute the tool.
        This is the primary entry point agents should call.
        """
        validation_error = self.validate_params(**kwargs)
        if validation_error:
            logger.warning(f"Tool '{self.name}' validation failed: {validation_error}")
            return ToolResult.fail(validation_error)

        try:
            logger.info(f"Executing tool: {self.name}")
            logger.debug(f"Tool '{self.name}' args: {kwargs}")
            result = self.execute(**kwargs)
            logger.debug(f"Tool '{self.name}' success={result.success}")
            return result
        except Exception as e:
            logger.error(f"Tool '{self.name}' raised exception: {e}", exc_info=True)
            return ToolResult.fail(f"Tool execution error: {str(e)}")

    def __repr__(self) -> str:
        return f"<Tool: {self.name}>"
