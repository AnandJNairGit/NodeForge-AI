"""
Apply Patch Tool.
Applies a unified diff patch string to a file.
"""
import os
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult


class ApplyPatchTool(BaseTool):
    """Applies a unified diff patch to a file."""

    @property
    def name(self) -> str:
        return "apply_patch"

    @property
    def description(self) -> str:
        return (
            "Apply a unified diff patch to a file. The patch should use standard "
            "unified diff format with lines prefixed by '+' (additions), '-' (deletions), "
            "or ' ' (context). Validates the patch against the current file before applying."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "path",
                "type": "string",
                "description": "Path to the file to patch.",
                "required": True,
            },
            {
                "name": "patch",
                "type": "string",
                "description": (
                    "The unified diff patch string. Lines starting with '-' are removed, "
                    "'+' are added, ' ' are context lines. Do NOT include file headers "
                    "(--- a/file, +++ b/file) or @@ hunk headers — just the raw diff lines."
                ),
                "required": True,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        path = kwargs["path"]
        patch = kwargs["patch"]

        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"File not found: {abs_path}")

        if not os.path.isfile(abs_path):
            return ToolResult.fail(f"Path is not a file: {abs_path}")

        try:
            with open(abs_path, "r", encoding="utf-8") as f:
                original_lines = f.readlines()

            patch_lines = patch.splitlines()

            # Parse the patch: collect context/remove lines for matching and add lines
            expected_old = []  # Lines we expect in the original (context + removed)
            new_content = []   # Lines for the result (context + added)

            for pline in patch_lines:
                if pline.startswith("-"):
                    # Remove line — expected in original, NOT in new
                    expected_old.append(pline[1:])
                elif pline.startswith("+"):
                    # Add line — NOT in original, IS in new
                    new_content.append(pline[1:])
                elif pline.startswith(" "):
                    # Context line — expected in both
                    content = pline[1:]
                    expected_old.append(content)
                    new_content.append(content)
                else:
                    # Treat unmarked lines as context
                    expected_old.append(pline)
                    new_content.append(pline)

            # Find where the patch applies in the original file
            original_stripped = [line.rstrip("\n").rstrip("\r") for line in original_lines]
            expected_stripped = [line.rstrip("\n").rstrip("\r") for line in expected_old]

            match_start = self._find_match(original_stripped, expected_stripped)

            if match_start is None:
                return ToolResult.fail(
                    "Patch validation failed: could not find the expected context/removed "
                    "lines in the file. The file may have been modified since the patch was created."
                )

            # Apply the patch
            result_lines = (
                original_stripped[:match_start]
                + new_content
                + original_stripped[match_start + len(expected_stripped):]
            )

            # Write back with newlines
            with open(abs_path, "w", encoding="utf-8") as f:
                for line in result_lines:
                    f.write(line + "\n")

            lines_added = sum(1 for p in patch_lines if p.startswith("+"))
            lines_removed = sum(1 for p in patch_lines if p.startswith("-"))

            return ToolResult.ok(
                f"Patch applied successfully to {abs_path}\n"
                f"  +{lines_added} lines added, -{lines_removed} lines removed\n"
                f"  New file: {len(result_lines)} lines",
                file_path=abs_path,
                lines_added=lines_added,
                lines_removed=lines_removed,
                new_line_count=len(result_lines),
            )

        except Exception as e:
            return ToolResult.fail(f"Failed to apply patch: {str(e)}")

    def _find_match(self, haystack: List[str], needle: List[str]) -> int | None:
        """
        Find the starting index in haystack where needle matches.
        Returns None if no match found.
        """
        if not needle:
            return 0

        needle_len = len(needle)
        for i in range(len(haystack) - needle_len + 1):
            if haystack[i : i + needle_len] == needle:
                return i
        return None
