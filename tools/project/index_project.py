"""
Index Project Tool.
Walks the project directory and indexes all source files into a data store.
"""
import os
import hashlib
import json
from typing import Any, Dict, List
from datetime import datetime

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

# Directories to skip during indexing
SKIP_DIRS = {
    "node_modules", ".git", "dist", "build",
    "coverage", ".nyc_output", ".idea", ".vscode", ".DS_Store",
}

# File extensions to index (Node.js API focused)
INDEXABLE_EXTENSIONS = {
    ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs",
    ".json", ".yaml", ".yml",
    ".md", ".html", ".css", ".scss",
    ".ejs", ".hbs", ".pug",
    ".sql", ".env.example",
}

# Max file size to index (500KB)
MAX_FILE_SIZE = 500 * 1024


class IndexProjectTool(BaseTool):
    """Indexes project source files for search and context retrieval."""

    @property
    def name(self) -> str:
        return "index_project"

    @property
    def description(self) -> str:
        return (
            "Walk the project directory and build an index of all source files. "
            "Stores metadata (path, size, hash, language) for each file. "
            "This index is used by other tools like retrieve_context and find_symbol."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "path",
                "type": "string",
                "description": "Root directory of the project to index.",
                "required": True,
            },
            {
                "name": "output_path",
                "type": "string",
                "description": "Where to save the index JSON file. Defaults to '.nodeforge/project_index.json'.",
                "required": False,
                "default": ".nodeforge/project_index.json",
            },
        ]

    def _get_language(self, ext: str) -> str:
        """Map file extension to language identifier."""
        mapping = {
            ".js": "javascript", ".jsx": "javascript",
            ".ts": "typescript", ".tsx": "typescript",
            ".mjs": "javascript", ".cjs": "javascript",
            ".json": "json",
            ".yaml": "yaml", ".yml": "yaml",
            ".md": "markdown",
            ".html": "html",
            ".ejs": "html", ".hbs": "handlebars", ".pug": "pug",
            ".css": "css", ".scss": "scss",
            ".sql": "sql",
        }
        return mapping.get(ext, "unknown")

    def _compute_hash(self, filepath: str) -> str:
        """Compute MD5 hash of a file for change detection."""
        hasher = hashlib.md5()
        try:
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception:
            return ""

    def execute(self, **kwargs) -> ToolResult:
        path = kwargs["path"]
        output_path = kwargs.get("output_path", ".nodeforge/project_index.json")

        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"Project path not found: {abs_path}")

        if not os.path.isdir(abs_path):
            return ToolResult.fail(f"Path is not a directory: {abs_path}")

        try:
            index = {
                "project_root": abs_path,
                "indexed_at": datetime.now().isoformat(),
                "files": [],
            }

            files_indexed = 0
            files_skipped = 0

            for root, dirs, files in os.walk(abs_path):
                # Prune ignored directories
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

                for filename in files:
                    _, ext = os.path.splitext(filename)
                    ext = ext.lower()

                    if ext not in INDEXABLE_EXTENSIONS:
                        files_skipped += 1
                        continue

                    filepath = os.path.join(root, filename)
                    rel_path = os.path.relpath(filepath, abs_path)

                    # Skip large files
                    try:
                        size = os.path.getsize(filepath)
                    except OSError:
                        files_skipped += 1
                        continue

                    if size > MAX_FILE_SIZE:
                        files_skipped += 1
                        continue

                    file_entry = {
                        "path": rel_path.replace("\\", "/"),
                        "absolute_path": filepath,
                        "extension": ext,
                        "language": self._get_language(ext),
                        "size_bytes": size,
                        "hash": self._compute_hash(filepath),
                    }

                    index["files"].append(file_entry)
                    files_indexed += 1

            # Save the index
            abs_output = os.path.abspath(output_path)
            os.makedirs(os.path.dirname(abs_output), exist_ok=True)

            with open(abs_output, "w", encoding="utf-8") as f:
                json.dump(index, f, indent=2)

            return ToolResult.ok(
                f"Project indexed successfully.\n"
                f"  Files indexed: {files_indexed}\n"
                f"  Files skipped: {files_skipped}\n"
                f"  Index saved to: {abs_output}",
                files_indexed=files_indexed,
                files_skipped=files_skipped,
                index_path=abs_output,
            )
        except Exception as e:
            return ToolResult.fail(f"Failed to index project: {str(e)}")
