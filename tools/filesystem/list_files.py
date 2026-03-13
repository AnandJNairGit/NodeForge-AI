"""
List Files Tool.
Recursively lists files and directories under a given path.
"""
import os
from typing import Any, Dict, List
from pathlib import Path
from fnmatch import fnmatch

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

# Default directories/patterns to ignore (Node.js focused)
DEFAULT_IGNORE_PATTERNS = [
    "node_modules",
    ".git",
    "dist",
    "build",
    "coverage",
    ".nyc_output",
    ".DS_Store",
    ".idea",
    ".vscode",
    "*.lock",
]


class ListFilesTool(BaseTool):
    """Lists files and directories in a project tree."""

    @property
    def name(self) -> str:
        return "list_files"

    @property
    def description(self) -> str:
        return (
            "List all files and directories under a given path, recursively. "
            "Supports max_depth, extension filtering, and ignores common "
            "directories like node_modules, .git, __pycache__, .venv by default."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "path",
                "type": "string",
                "description": "Root directory path to list.",
                "required": True,
            },
            {
                "name": "max_depth",
                "type": "integer",
                "description": "Maximum recursion depth. -1 for unlimited.",
                "required": False,
                "default": -1,
            },
            {
                "name": "extensions",
                "type": "array",
                "description": "Filter by file extensions (e.g. ['.js', '.py']). Empty = all files.",
                "required": False,
                "default": [],
            },
            {
                "name": "include_hidden",
                "type": "boolean",
                "description": "Include hidden files/directories (starting with '.').",
                "required": False,
                "default": False,
            },
        ]

    def _should_ignore(self, name: str, include_hidden: bool) -> bool:
        """Check if a file/dir should be ignored."""
        if not include_hidden and name.startswith("."):
            return True
        for pattern in DEFAULT_IGNORE_PATTERNS:
            if fnmatch(name, pattern):
                return True
        return False

    def execute(self, **kwargs) -> ToolResult:
        path = kwargs["path"]
        max_depth = kwargs.get("max_depth", -1)
        extensions = kwargs.get("extensions", [])
        include_hidden = kwargs.get("include_hidden", False)

        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"Path not found: {abs_path}")

        if not os.path.isdir(abs_path):
            return ToolResult.fail(f"Path is not a directory: {abs_path}")

        # Normalize extensions (ensure they start with '.')
        if extensions:
            extensions = [
                ext if ext.startswith(".") else f".{ext}" for ext in extensions
            ]

        try:
            tree_lines = []
            file_count = 0
            dir_count = 0

            self._walk_tree(
                abs_path,
                abs_path,
                tree_lines,
                extensions,
                include_hidden,
                max_depth,
                current_depth=0,
                counters={"files": 0, "dirs": 0},
            )

            # Count from the walk
            for line in tree_lines:
                if line.rstrip().endswith("/"):
                    dir_count += 1
                else:
                    file_count += 1

            output = "\n".join(tree_lines)
            summary = f"\n\n📁 {dir_count} directories, 📄 {file_count} files"
            output += summary

            return ToolResult.ok(
                output,
                root_path=abs_path,
                file_count=file_count,
                dir_count=dir_count,
            )
        except PermissionError:
            return ToolResult.fail(f"Permission denied: {abs_path}")
        except Exception as e:
            return ToolResult.fail(f"Failed to list files: {str(e)}")

    def _walk_tree(
        self,
        root: str,
        current: str,
        lines: List[str],
        extensions: List[str],
        include_hidden: bool,
        max_depth: int,
        current_depth: int,
        counters: Dict[str, int],
        prefix: str = "",
    ) -> None:
        """Recursively walk and build a tree representation."""
        if max_depth != -1 and current_depth > max_depth:
            return

        try:
            entries = sorted(os.listdir(current))
        except PermissionError:
            lines.append(f"{prefix}[permission denied]")
            return

        # Separate dirs and files
        dirs = []
        files = []
        for entry in entries:
            if self._should_ignore(entry, include_hidden):
                continue
            full_path = os.path.join(current, entry)
            if os.path.isdir(full_path):
                dirs.append(entry)
            else:
                if extensions:
                    _, ext = os.path.splitext(entry)
                    if ext.lower() not in extensions:
                        continue
                files.append(entry)

        all_entries = [(d, True) for d in dirs] + [(f, False) for f in files]
        total = len(all_entries)

        for i, (entry, is_dir) in enumerate(all_entries):
            is_last = i == total - 1
            connector = "└── " if is_last else "├── "
            child_prefix = "    " if is_last else "│   "

            if is_dir:
                lines.append(f"{prefix}{connector}{entry}/")
                counters["dirs"] += 1
                self._walk_tree(
                    root,
                    os.path.join(current, entry),
                    lines,
                    extensions,
                    include_hidden,
                    max_depth,
                    current_depth + 1,
                    counters,
                    prefix + child_prefix,
                )
            else:
                lines.append(f"{prefix}{connector}{entry}")
                counters["files"] += 1
