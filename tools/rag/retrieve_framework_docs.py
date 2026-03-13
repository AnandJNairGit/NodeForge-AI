"""
Retrieve Framework Docs Tool.
Queries the framework_docs Chroma collection to retrieve relevant
Node.js, Express, PostgreSQL, and backend architecture documentation.
"""
import logging
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult
from rag.retriever import ChromaRetriever, COLLECTION_FRAMEWORK_DOCS

logger = logging.getLogger(__name__)

# Valid tags for the framework docs collection
VALID_TAGS = ["node", "express", "postgres", "auth", "api_design", "middleware", "database", "security"]


class RetrieveFrameworkDocsTool(BaseTool):
    """
    Retrieves relevant framework documentation snippets from the knowledge base.

    Queries the framework_docs vector collection containing:
        - Node.js core API docs
        - Express routing, middleware, and configuration
        - PostgreSQL query patterns and schema design
        - Authentication patterns (JWT, sessions, OAuth)
        - Backend architecture guidelines
    """

    def __init__(self):
        self._retriever = None

    @property
    def _lazy_retriever(self) -> ChromaRetriever:
        """Lazily initialize the retriever on first use."""
        if self._retriever is None:
            self._retriever = ChromaRetriever()
        return self._retriever

    @property
    def name(self) -> str:
        return "retrieve_framework_docs"

    @property
    def description(self) -> str:
        return (
            "Retrieve relevant framework documentation for Node.js backend development. "
            "Searches documentation for Express, Node.js, PostgreSQL, authentication, "
            "and API design patterns. Returns the most relevant documentation snippets "
            "with code examples when available."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "query",
                "type": "string",
                "description": (
                    "Documentation search query. Examples: "
                    "'express jwt authentication', "
                    "'postgres pagination query', "
                    "'node file upload middleware'."
                ),
                "required": True,
            },
            {
                "name": "top_k",
                "type": "integer",
                "description": "Number of documentation snippets to return. Default is 5.",
                "required": False,
                "default": 5,
            },
            {
                "name": "tags",
                "type": "string",
                "description": (
                    "Filter by tag. Valid tags: node, express, postgres, auth, "
                    "api_design, middleware, database, security."
                ),
                "required": False,
            },
            {
                "name": "min_relevance",
                "type": "number",
                "description": (
                    "Maximum distance threshold for relevance filtering. "
                    "Lower values = stricter filtering. Default is 1.5."
                ),
                "required": False,
                "default": 1.5,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs["query"]
        top_k = kwargs.get("top_k", 5)
        tags = kwargs.get("tags")
        min_relevance = kwargs.get("min_relevance", 1.5)

        # Build metadata filter for tags
        where = None
        if tags:
            tag = tags.strip().lower()
            if tag not in VALID_TAGS:
                return ToolResult.fail(
                    f"Invalid tag: '{tag}'. Valid tags: {', '.join(VALID_TAGS)}"
                )
            where = {"tags": {"$contains": tag}}

        try:
            retriever = self._lazy_retriever

            # Check if collection has data
            stats = retriever.get_collection_stats(COLLECTION_FRAMEWORK_DOCS)
            if stats["count"] == 0:
                return ToolResult.ok(
                    "The framework documentation collection is empty. "
                    "Ingest documentation first using the RAG ingestion pipeline.",
                    match_count=0,
                )

            # Retrieve relevant docs
            results = retriever.retrieve(
                collection=COLLECTION_FRAMEWORK_DOCS,
                query=query,
                top_k=top_k,
                where=where,
                min_relevance=min_relevance,
            )

            if not results:
                return ToolResult.ok(
                    f"No relevant documentation found for: '{query}'",
                    match_count=0,
                )

            # Format output for LLM consumption
            output = retriever.format_results_for_prompt(
                results, header="Framework Documentation"
            )

            return ToolResult.ok(
                output,
                match_count=len(results),
                collection=COLLECTION_FRAMEWORK_DOCS,
                top_score=results[0].score if results else 0,
            )

        except Exception as e:
            logger.error(f"Framework docs retrieval failed: {e}", exc_info=True)
            return ToolResult.fail(f"Framework docs retrieval failed: {str(e)}")
