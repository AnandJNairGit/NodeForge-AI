"""
Edit File Tool.
Replaces a target string or line range in a file with new content.
"""
import os
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult


class EditFileTool(BaseTool):
    """Edits a file by replacing target content with new content."""

    @property
    def name(self) -> str:
        return "edit_file"

    @property
    def description(self) -> str:
        return (
            "Edit an existing file by replacing a target string with new content. "
            "You can either replace an exact string match, or replace a specific line range. "
            "Provide either 'target' + 'replacement', or 'start_line' + 'end_line' + 'replacement'."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "path",
                "type": "string",
                "description": "Path to the file to edit.",
                "required": True,
            },
            {
                "name": "target",
                "type": "string",
                "description": "The exact string to find and replace. Mutually exclusive with start_line/end_line.",
                "required": False,
            },
            {
                "name": "replacement",
                "type": "string",
                "description": "The new content to replace the target with.",
                "required": True,
            },
            {
                "name": "start_line",
                "type": "integer",
                "description": "Start line to replace (1-indexed). Used with end_line.",
                "required": False,
            },
            {
                "name": "end_line",
                "type": "integer",
                "description": "End line to replace (1-indexed, inclusive). Used with start_line.",
                "required": False,
            },
            {
                "name": "encoding",
                "type": "string",
                "description": "File encoding.",
                "required": False,
                "default": "utf-8",
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        path = kwargs["path"]
        target = kwargs.get("target")
        replacement = kwargs["replacement"]
        start_line = kwargs.get("start_line")
        end_line = kwargs.get("end_line")
        encoding = kwargs.get("encoding", "utf-8")

        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"File not found: {abs_path}")

        if not os.path.isfile(abs_path):
            return ToolResult.fail(f"Path is not a file: {abs_path}")

        # Determine edit mode
        use_line_range = start_line is not None and end_line is not None
        use_target = target is not None

        if not use_line_range and not use_target:
            return ToolResult.fail(
                "Must provide either 'target' string or 'start_line' + 'end_line'."
            )

        try:
            with open(abs_path, "r", encoding=encoding) as f:
                content = f.read()

            if use_target:
                # String replacement mode
                if target not in content:
                    return ToolResult.fail(
                        f"Target string not found in file: {abs_path}"
                    )

                occurrence_count = content.count(target)
                new_content = content.replace(target, replacement, 1)

                edit_info = f"Replaced 1 occurrence of target string"
                if occurrence_count > 1:
                    edit_info += f" ({occurrence_count} total occurrences exist)"

            else:
                # Line range replacement mode
                lines = content.splitlines(keepends=True)
                total = len(lines)

                if start_line < 1 or start_line > total:
                    return ToolResult.fail(
                        f"start_line ({start_line}) out of range (1-{total})"
                    )
                if end_line < start_line or end_line > total:
                    return ToolResult.fail(
                        f"end_line ({end_line}) out of range ({start_line}-{total})"
                    )

                # Replace the line range
                replacement_lines = replacement.splitlines(keepends=True)
                # Ensure the replacement ends with a newline if the original did
                if replacement_lines and not replacement_lines[-1].endswith("\n"):
                    replacement_lines[-1] += "\n"

                lines[start_line - 1 : end_line] = replacement_lines
                new_content = "".join(lines)

                lines_removed = end_line - start_line + 1
                lines_added = len(replacement_lines)
                edit_info = (
                    f"Replaced lines {start_line}-{end_line} "
                    f"({lines_removed} lines → {lines_added} lines)"
                )

            # Write back
            with open(abs_path, "w", encoding=encoding) as f:
                f.write(new_content)

            new_line_count = len(new_content.splitlines())

            return ToolResult.ok(
                f"File edited successfully: {abs_path}\n{edit_info}",
                file_path=abs_path,
                line_count=new_line_count,
            )
        except Exception as e:
            return ToolResult.fail(f"Failed to edit file: {str(e)}")
