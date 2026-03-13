"""
Read File Tool.
Reads the entire content of a file and returns it.
"""
import os
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult


class ReadFileTool(BaseTool):
    """Reads the full contents of a file at a given path."""

    @property
    def name(self) -> str:
        return "read_file"

    @property
    def description(self) -> str:
        return (
            "Read the entire content of a file. "
            "Returns the file contents as a string with line numbers."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "path",
                "type": "string",
                "description": "Absolute or relative path to the file to read.",
                "required": True,
            },
            {
                "name": "encoding",
                "type": "string",
                "description": "File encoding to use.",
                "required": False,
                "default": "utf-8",
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        path = kwargs["path"]
        encoding = kwargs.get("encoding", "utf-8")

        # Resolve to absolute path
        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"File not found: {abs_path}")

        if not os.path.isfile(abs_path):
            return ToolResult.fail(f"Path is not a file: {abs_path}")

        try:
            with open(abs_path, "r", encoding=encoding) as f:
                content = f.read()

            lines = content.splitlines()
            line_count = len(lines)

            # Add line numbers for LLM readability
            numbered_lines = []
            for i, line in enumerate(lines, 1):
                numbered_lines.append(f"{i}: {line}")
            numbered_content = "\n".join(numbered_lines)

            return ToolResult.ok(
                numbered_content,
                file_path=abs_path,
                line_count=line_count,
                size_bytes=os.path.getsize(abs_path),
            )
        except UnicodeDecodeError:
            return ToolResult.fail(
                f"Cannot read file with encoding '{encoding}': {abs_path}"
            )
        except PermissionError:
            return ToolResult.fail(f"Permission denied: {abs_path}")
        except Exception as e:
            return ToolResult.fail(f"Failed to read file: {str(e)}")
