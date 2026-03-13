"""
Find Symbol Tool.
Finds definitions of functions, classes, or variables by name using regex
heuristics for Node.js (JavaScript / TypeScript).
"""
import os
import re
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

# Directories to skip
SKIP_DIRS = {
    "node_modules", ".git", "dist", "build",
    "coverage", ".nyc_output", ".idea", ".vscode",
}

# Node.js / JavaScript / TypeScript definition patterns
# Each pattern is a regex that captures a symbol definition
JS_DEFINITION_PATTERNS = [
    r"(?:export\s+)?(?:async\s+)?function\s+{symbol}\s*\(",          # function foo(
    r"(?:export\s+)?(?:const|let|var)\s+{symbol}\s*=",               # const foo =
    r"(?:export\s+)?class\s+{symbol}\s*(?:extends|implements|\{{)",  # class Foo {
    r"{symbol}\s*\(.*\)\s*\{{",                                      # foo() { (method)
    r"(?:export\s+)?(?:const|let|var)\s+{symbol}\s*:",               # const foo: (TS typed)
    r"module\.exports\s*=\s*{symbol}",                               # module.exports = foo
    r"module\.exports\.{symbol}\s*=",                                # module.exports.foo =
    r"exports\.{symbol}\s*=",                                        # exports.foo =
    r"(?:export\s+)?(?:interface|type|enum)\s+{symbol}\s*[\{<=]",    # TS: interface/type/enum
    r"(?:export\s+default\s+)?(?:async\s+)?function\s+{symbol}\s*\(", # export default function
    r"router\.\w+\s*\(\s*['\"].*{symbol}",                           # router.get('/foo'
]

# File extensions this tool searches
NODE_EXTENSIONS = {".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs"}

MAX_RESULTS = 30


class FindSymbolTool(BaseTool):
    """Finds symbol definitions (functions, classes, variables) in Node.js projects."""

    @property
    def name(self) -> str:
        return "find_symbol"

    @property
    def description(self) -> str:
        return (
            "Find where a function, class, or variable is defined in the Node.js project. "
            "Searches JavaScript and TypeScript files using regex patterns. "
            "Returns file path, line number, and the definition line."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "symbol",
                "type": "string",
                "description": "Name of the symbol to find (function, class, or variable name).",
                "required": True,
            },
            {
                "name": "path",
                "type": "string",
                "description": "Directory to search in. Defaults to current directory.",
                "required": False,
                "default": ".",
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        symbol = kwargs["symbol"]
        path = kwargs.get("path", ".")

        abs_path = os.path.abspath(path)

        if not os.path.exists(abs_path):
            return ToolResult.fail(f"Path not found: {abs_path}")

        results = []

        try:
            # Compile patterns with the actual symbol name
            compiled = []
            for pat_template in JS_DEFINITION_PATTERNS:
                pat_str = pat_template.replace("{symbol}", re.escape(symbol))
                try:
                    compiled.append(re.compile(pat_str))
                except re.error:
                    continue

            for root, dirs, files in os.walk(abs_path):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

                for filename in files:
                    _, ext = os.path.splitext(filename)
                    ext = ext.lower()

                    if ext not in NODE_EXTENSIONS:
                        continue

                    filepath = os.path.join(root, filename)
                    rel_path = os.path.relpath(filepath, abs_path)

                    try:
                        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                            for line_num, line in enumerate(f, 1):
                                for pat in compiled:
                                    if pat.search(line):
                                        results.append({
                                            "file": rel_path,
                                            "line": line_num,
                                            "content": line.rstrip(),
                                        })
                                        break  # One match per line is enough

                                if len(results) >= MAX_RESULTS:
                                    break
                    except (PermissionError, OSError):
                        continue

                    if len(results) >= MAX_RESULTS:
                        break
                if len(results) >= MAX_RESULTS:
                    break

            if not results:
                return ToolResult.ok(
                    f"Symbol '{symbol}' not found in any JS/TS source files.",
                    match_count=0,
                )

            output_lines = []
            for r in results:
                output_lines.append(f"{r['file']}:{r['line']}: {r['content']}")

            output = "\n".join(output_lines)
            return ToolResult.ok(
                output,
                match_count=len(results),
            )
        except Exception as e:
            return ToolResult.fail(f"Find symbol failed: {str(e)}")
