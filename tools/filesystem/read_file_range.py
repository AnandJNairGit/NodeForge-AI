"""
Read File Range Tool.
Reads a specific range of lines from a file (1-indexed).
"""
import os
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult


class ReadFileRangeTool(BaseTool):
    """Reads a specific line range from a file."""

    @property
    def name(self) -> str:
        return "read_file_range"

    @property
    def description(self) -> str:
        return (
            "Read a specific range of lines from a file. "
            "Lines are 1-indexed. Returns the lines with line numbers."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "path",
                "type": "string",
                "description": "Absolute or relative path to the file.",
                "required": True,
            },
            {
                "name": "start_line",
                "type": "integer",
                "description": "Start line number (1-indexed, inclusive).",
                "required": True,
            },
            {
                "name": "end_line",
                "type": "integer",
                "description": "End line number (1-indexed, inclusive).",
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
        start_line = kwargs["start_line"]
        end_line = kwargs["end_line"]
        encoding = kwargs.get("encoding", "utf-8")

        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"File not found: {abs_path}")

        if not os.path.isfile(abs_path):
            return ToolResult.fail(f"Path is not a file: {abs_path}")

        if start_line < 1:
            return ToolResult.fail("start_line must be >= 1")

        if end_line < start_line:
            return ToolResult.fail("end_line must be >= start_line")

        try:
            with open(abs_path, "r", encoding=encoding) as f:
                all_lines = f.readlines()

            total_lines = len(all_lines)

            if start_line > total_lines:
                return ToolResult.fail(
                    f"start_line ({start_line}) exceeds total lines ({total_lines})"
                )

            # Clamp end_line to total
            actual_end = min(end_line, total_lines)
            selected = all_lines[start_line - 1 : actual_end]

            numbered_lines = []
            for i, line in enumerate(selected, start_line):
                numbered_lines.append(f"{i}: {line.rstrip()}")
            output = "\n".join(numbered_lines)

            return ToolResult.ok(
                output,
                file_path=abs_path,
                start_line=start_line,
                end_line=actual_end,
                total_lines=total_lines,
                lines_returned=len(selected),
            )
        except UnicodeDecodeError:
            return ToolResult.fail(
                f"Cannot read file with encoding '{encoding}': {abs_path}"
            )
        except Exception as e:
            return ToolResult.fail(f"Failed to read file range: {str(e)}")
