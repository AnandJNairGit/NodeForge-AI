"""
Retrieve Code Patterns Tool.
Queries the code_patterns Chroma collection to retrieve curated, high-quality
backend implementation patterns for consistent code generation.
"""
import logging
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult
from rag.retriever import ChromaRetriever, COLLECTION_CODE_PATTERNS

logger = logging.getLogger(__name__)

# Valid pattern categories
VALID_CATEGORIES = [
    "controller", "service", "middleware", "repository",
    "model", "route", "query", "auth", "validation", "error_handling",
]


class RetrieveCodePatternsTool(BaseTool):
    """
    Retrieves high-quality backend implementation patterns from the pattern library.

    Curated patterns include:
        - Express controller structure
        - Service layer architecture
        - Repository patterns (database access)
        - Authentication middleware (JWT, sessions)
        - Pagination query patterns
        - Error handling strategies
        - Input validation patterns

    These patterns guide the LLM to produce consistent, production-grade code.
    """

    def __init__(self):
        self._retriever = None

    @property
    def _lazy_retriever(self) -> ChromaRetriever:
        if self._retriever is None:
            self._retriever = ChromaRetriever()
        return self._retriever

    @property
    def name(self) -> str:
        return "retrieve_code_patterns"

    @property
    def description(self) -> str:
        return (
            "Retrieve curated backend code patterns and best-practice implementations. "
            "Returns high-quality Node.js/Express examples for controllers, services, "
            "middleware, database queries, authentication, and error handling. "
            "Use this to guide code generation with production-grade patterns."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "query",
                "type": "string",
                "description": (
                    "What pattern are you looking for? Examples: "
                    "'express login controller', "
                    "'postgres insert with returning', "
                    "'jwt middleware express', "
                    "'pagination query pattern'."
                ),
                "required": True,
            },
            {
                "name": "top_k",
                "type": "integer",
                "description": "Number of patterns to return. Default is 3 (fewer, higher quality).",
                "required": False,
                "default": 3,
            },
            {
                "name": "category",
                "type": "string",
                "description": (
                    "Filter by pattern category. Valid categories: "
                    "controller, service, middleware, repository, model, "
                    "route, query, auth, validation, error_handling."
                ),
                "required": False,
            },
            {
                "name": "min_relevance",
                "type": "number",
                "description": (
                    "Maximum distance threshold. Lower = stricter. Default is 1.2 "
                    "(stricter than docs retrieval since patterns must be highly relevant)."
                ),
                "required": False,
                "default": 1.2,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs["query"]
        top_k = kwargs.get("top_k", 3)
        category = kwargs.get("category")
        min_relevance = kwargs.get("min_relevance", 1.2)

        # Build metadata filter for category
        where = None
        if category:
            cat = category.strip().lower()
            if cat not in VALID_CATEGORIES:
                return ToolResult.fail(
                    f"Invalid category: '{cat}'. Valid categories: {', '.join(VALID_CATEGORIES)}"
                )
            where = {"tags": {"$contains": cat}}

        try:
            retriever = self._lazy_retriever

            # Check if collection has data
            stats = retriever.get_collection_stats(COLLECTION_CODE_PATTERNS)
            if stats["count"] == 0:
                return ToolResult.ok(
                    "The code patterns collection is empty. "
                    "Ingest curated patterns into the vector store first.",
                    match_count=0,
                )

            # Retrieve patterns (stricter relevance by default)
            results = retriever.retrieve(
                collection=COLLECTION_CODE_PATTERNS,
                query=query,
                top_k=top_k,
                where=where,
                min_relevance=min_relevance,
            )

            if not results:
                filter_msg = f" (category: '{category}')" if category else ""
                return ToolResult.ok(
                    f"No matching code patterns found for: '{query}'{filter_msg}",
                    match_count=0,
                )

            # Format with pattern-specific presentation
            output_parts = [f"=== Code Patterns ===\n"]

            for i, result in enumerate(results, 1):
                # Pattern name from section or metadata
                pattern_name = (
                    result.section
                    or result.metadata.get("pattern_name", "")
                    or f"Pattern {i}"
                )

                # Category from tags
                categories = result.tags if result.tags else ["general"]

                # Source attribution
                source = result.source or "pattern library"

                score_str = f"(relevance: {result.score:.4f})"

                output_parts.append(
                    f"[{i}] {pattern_name} [{', '.join(categories)}] {score_str}\n"
                    f"Source: {source}\n"
                    f"{'─' * 40}\n"
                    f"{result.content.strip()}\n"
                    f"{'─' * 40}\n"
                )

            output = "\n".join(output_parts)

            return ToolResult.ok(
                output,
                match_count=len(results),
                collection=COLLECTION_CODE_PATTERNS,
                top_score=results[0].score if results else 0,
            )

        except Exception as e:
            logger.error(f"Code patterns retrieval failed: {e}", exc_info=True)
            return ToolResult.fail(f"Code patterns retrieval failed: {str(e)}")
