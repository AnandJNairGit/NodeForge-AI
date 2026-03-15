"""
Create File Tool.
Creates a new file with the given content, optionally creating parent directories.
"""
import os
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult


class CreateFileTool(BaseTool):
    """Creates a new file with specified content."""

    @property
    def name(self) -> str:
        return "create_file"

    @property
    def description(self) -> str:
        return (
            "Create a new file at the specified path with the given content. "
            "Parent directories are created automatically. "
            "Will not overwrite existing files unless overwrite is set to true."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "path",
                "type": "string",
                "description": "Path where the file should be created.",
                "required": True,
            },
            {
                "name": "content",
                "type": "string",
                "description": "Content to write to the file.",
                "required": True,
            },
            {
                "name": "overwrite",
                "type": "boolean",
                "description": "If true, overwrite an existing file. Default is false.",
                "required": False,
                "default": False,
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
        content = kwargs["content"]
        overwrite = kwargs.get("overwrite", False)
        encoding = kwargs.get("encoding", "utf-8")

        abs_path = os.path.abspath(path)

        # Check for existing file
        if os.path.exists(abs_path) and not overwrite:
            return ToolResult.fail(
                f"File already exists: {abs_path}. Set overwrite=true to replace it."
            )

        try:
            # Create parent directories if they don't exist
            parent_dir = os.path.dirname(abs_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)

            with open(abs_path, "w", encoding=encoding) as f:
                f.write(content)

            line_count = len(content.splitlines())
            size_bytes = os.path.getsize(abs_path)

            return ToolResult.ok(
                f"File created successfully: {abs_path}",
                file_path=abs_path,
                line_count=line_count,
                size_bytes=size_bytes,
                created_dirs=parent_dir if not os.path.exists(parent_dir) else None,
            )
        except PermissionError:
            return ToolResult.fail(f"Permission denied: {abs_path}")
        except Exception as e:
            return ToolResult.fail(f"Failed to create file: {str(e)}")
