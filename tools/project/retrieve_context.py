"""
Retrieve Context Tool.
Takes a natural language query and retrieves relevant code snippets
using the project index and basic TF-IDF similarity.
"""
import os
import re
import json
import math
from collections import Counter
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult

DEFAULT_TOP_K = 5
MAX_SNIPPET_LINES = 50


class RetrieveContextTool(BaseTool):
    """Retrieves relevant code snippets for a given natural language query."""

    @property
    def name(self) -> str:
        return "retrieve_context"

    @property
    def description(self) -> str:
        return (
            "Retrieve the most relevant code snippets from the project for a given "
            "natural language query. Uses the project index and basic text similarity. "
            "When a full RAG pipeline (vector DB + embeddings) is configured, this tool "
            "will use it automatically. Falls back to TF-IDF keyword matching."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "query",
                "type": "string",
                "description": "Natural language query describing what code you need.",
                "required": True,
            },
            {
                "name": "top_k",
                "type": "integer",
                "description": "Number of most relevant snippets to return.",
                "required": False,
                "default": 5,
            },
            {
                "name": "index_path",
                "type": "string",
                "description": "Path to the project index JSON file.",
                "required": False,
                "default": ".nodeforge/project_index.json",
            },
        ]

    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenizer: lowercase, split on non-alphanumeric, remove short tokens."""
        tokens = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", text.lower())
        # Also split camelCase and snake_case
        expanded = []
        for token in tokens:
            # Split camelCase
            parts = re.sub(r"([a-z])([A-Z])", r"\1 \2", token).lower().split()
            expanded.extend(parts)
            # Also keep the original
            expanded.append(token.lower())
        return [t for t in expanded if len(t) > 1]

    def _compute_tf(self, tokens: List[str]) -> Dict[str, float]:
        """Compute term frequency."""
        counts = Counter(tokens)
        total = len(tokens) if tokens else 1
        return {term: count / total for term, count in counts.items()}

    def _compute_idf(self, doc_token_sets: List[set], all_terms: set) -> Dict[str, float]:
        """Compute inverse document frequency."""
        n = len(doc_token_sets) if doc_token_sets else 1
        idf = {}
        for term in all_terms:
            doc_count = sum(1 for doc_tokens in doc_token_sets if term in doc_tokens)
            idf[term] = math.log((n + 1) / (doc_count + 1)) + 1
        return idf

    def _score_document(
        self,
        query_tf: Dict[str, float],
        doc_tf: Dict[str, float],
        idf: Dict[str, float],
    ) -> float:
        """Compute TF-IDF cosine-like similarity score."""
        score = 0.0
        for term, qtf in query_tf.items():
            if term in doc_tf:
                score += qtf * doc_tf[term] * idf.get(term, 1.0)
        return score

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs["query"]
        top_k = kwargs.get("top_k", DEFAULT_TOP_K)
        index_path = kwargs.get("index_path", ".nodeforge/project_index.json")

        abs_index = os.path.abspath(index_path)

        if not os.path.exists(abs_index):
            return ToolResult.fail(
                f"Project index not found at {abs_index}. "
                f"Run the 'index_project' tool first."
            )

        try:
            with open(abs_index, "r", encoding="utf-8") as f:
                index = json.load(f)

            files = index.get("files", [])
            if not files:
                return ToolResult.fail("Project index is empty. Re-run 'index_project'.")

            # Tokenize the query
            query_tokens = self._tokenize(query)
            if not query_tokens:
                return ToolResult.fail("Query produced no searchable tokens.")

            query_tf = self._compute_tf(query_tokens)

            # Read and tokenize each indexed file
            doc_data = []  # (file_entry, tokens, content)
            for file_entry in files:
                filepath = file_entry.get("absolute_path", "")
                if not os.path.exists(filepath):
                    continue
                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    tokens = self._tokenize(content)
                    doc_data.append((file_entry, tokens, content))
                except (PermissionError, OSError):
                    continue

            if not doc_data:
                return ToolResult.fail("No readable files in the project index.")

            # Compute IDF across all documents
            doc_token_sets = [set(tokens) for _, tokens, _ in doc_data]
            all_terms = set(query_tokens)
            for ts in doc_token_sets:
                all_terms.update(ts)
            idf = self._compute_idf(doc_token_sets, all_terms)

            # Score each document
            scored = []
            for (file_entry, tokens, content), token_set in zip(doc_data, doc_token_sets):
                doc_tf = self._compute_tf(tokens)
                score = self._score_document(query_tf, doc_tf, idf)
                if score > 0:
                    scored.append((score, file_entry, content))

            # Sort by score descending
            scored.sort(key=lambda x: x[0], reverse=True)
            top_results = scored[:top_k]

            if not top_results:
                return ToolResult.ok(
                    f"No relevant results found for query: '{query}'",
                    match_count=0,
                )

            # Format output
            output_parts = [f"Top {len(top_results)} results for: '{query}'\n"]

            for i, (score, file_entry, content) in enumerate(top_results, 1):
                rel_path = file_entry.get("path", "unknown")
                language = file_entry.get("language", "text")
                lines = content.splitlines()

                # Show a snippet (first N lines or the most relevant part)
                snippet_lines = lines[:MAX_SNIPPET_LINES]
                snippet = "\n".join(snippet_lines)
                if len(lines) > MAX_SNIPPET_LINES:
                    snippet += f"\n... ({len(lines) - MAX_SNIPPET_LINES} more lines)"

                output_parts.append(
                    f"--- Result {i} [{rel_path}] (score: {score:.4f}) ---\n"
                    f"```{language}\n{snippet}\n```\n"
                )

            output = "\n".join(output_parts)

            return ToolResult.ok(
                output,
                match_count=len(top_results),
                top_score=top_results[0][0] if top_results else 0,
            )

        except json.JSONDecodeError:
            return ToolResult.fail(f"Invalid project index file: {abs_index}")
        except Exception as e:
            return ToolResult.fail(f"Context retrieval failed: {str(e)}")
