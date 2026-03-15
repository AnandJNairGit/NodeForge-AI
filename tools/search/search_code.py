"""
Search Code Tool.
Searches for a text pattern (literal or regex) across all files in a directory.
"""
import os
import re
from typing import Any, Dict, List
from fnmatch import fnmatch

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

# Directories to skip during search
SKIP_DIRS = {
    "node_modules", ".git", "dist", "build",
    "coverage", ".nyc_output", ".idea", ".vscode", ".DS_Store",
}

# Binary file extensions to skip
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".bmp",
    ".pdf", ".zip", ".tar", ".gz", ".exe", ".dll",
    ".woff", ".woff2", ".ttf", ".eot", ".mp3", ".mp4",
    ".lock",
}

MAX_RESULTS = 50


class SearchCodeTool(BaseTool):
    """Searches for text patterns across project files."""

    @property
    def name(self) -> str:
        return "search_code"

    @property
    def description(self) -> str:
        return (
            "Search for a text pattern (literal string or regex) across all files "
            "in a directory. Returns matching file paths, line numbers, and line content. "
            "Results are capped at 50 matches."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "query",
                "type": "string",
                "description": "The search pattern (literal text or regex).",
                "required": True,
            },
            {
                "name": "path",
                "type": "string",
                "description": "Directory to search in. Defaults to current directory.",
                "required": False,
                "default": ".",
            },
            {
                "name": "is_regex",
                "type": "boolean",
                "description": "Treat query as a regex pattern.",
                "required": False,
                "default": False,
            },
            {
                "name": "case_insensitive",
                "type": "boolean",
                "description": "Perform case-insensitive search.",
                "required": False,
                "default": False,
            },
            {
                "name": "include_extensions",
                "type": "array",
                "description": "Only search files with these extensions (e.g. ['.js', '.ts']).",
                "required": False,
                "default": [],
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs["query"]
        path = kwargs.get("path", ".")
        is_regex = kwargs.get("is_regex", False)
        case_insensitive = kwargs.get("case_insensitive", False)
        include_extensions = kwargs.get("include_extensions", [])

        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"Path not found: {abs_path}")

        # Compile the pattern
        try:
            flags = re.IGNORECASE if case_insensitive else 0
            if is_regex:
                pattern = re.compile(query, flags)
            else:
                pattern = re.compile(re.escape(query), flags)
        except re.error as e:
            return ToolResult.fail(f"Invalid regex pattern: {str(e)}")

        # Normalize extensions
        if include_extensions:
            include_extensions = [
                ext if ext.startswith(".") else f".{ext}"
                for ext in include_extensions
            ]

        matches = []
        files_searched = 0

        try:
            for root, dirs, files in os.walk(abs_path):
                # Prune ignored directories
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

                for filename in files:
                    # Skip binary files
                    _, ext = os.path.splitext(filename)
                    if ext.lower() in BINARY_EXTENSIONS:
                        continue

                    # Extension filter
                    if include_extensions and ext.lower() not in include_extensions:
                        continue

                    filepath = os.path.join(root, filename)
                    rel_path = os.path.relpath(filepath, abs_path)
                    files_searched += 1

                    try:
                        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                            for line_num, line in enumerate(f, 1):
                                if pattern.search(line):
                                    matches.append({
                                        "file": rel_path,
                                        "line": line_num,
                                        "content": line.rstrip(),
                                    })
                                    if len(matches) >= MAX_RESULTS:
                                        break
                    except (PermissionError, OSError):
                        continue

                    if len(matches) >= MAX_RESULTS:
                        break
                if len(matches) >= MAX_RESULTS:
                    break

            if not matches:
                return ToolResult.ok(
                    f"No matches found for '{query}' in {files_searched} files.",
                    match_count=0,
                    files_searched=files_searched,
                )

            # Format output
            output_lines = []
            for m in matches:
                output_lines.append(f"{m['file']}:{m['line']}: {m['content']}")

            output = "\n".join(output_lines)
            truncated = len(matches) >= MAX_RESULTS

            if truncated:
                output += f"\n\n... results capped at {MAX_RESULTS} matches."

            return ToolResult.ok(
                output,
                match_count=len(matches),
                files_searched=files_searched,
                truncated=truncated,
            )
        except Exception as e:
            return ToolResult.fail(f"Search failed: {str(e)}")
