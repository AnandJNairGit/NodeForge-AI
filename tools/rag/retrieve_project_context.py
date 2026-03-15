"""
Retrieve Project Context Tool.
Queries the project_code Chroma collection to retrieve relevant code
snippets from the currently indexed project.
"""
import logging
from typing import Any, Dict, List

from tools.base_tool import BaseTool
from tools.tool_result import ToolResult
from rag.retriever import ChromaRetriever, COLLECTION_PROJECT_CODE

logger = logging.getLogger(__name__)


class RetrieveProjectContextTool(BaseTool):
    """
    Retrieves relevant code snippets from the current project's vector index.

    Critical for enabling the agent to:
        - Understand existing code before making changes
        - Find related functions/routes/models across files
        - Avoid duplicate logic
        - Follow existing project architecture patterns

    Queries the project_code collection containing indexed source files:
        - Controllers, services, routes, models
        - Extracted functions and classes
        - Configuration files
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
        return "retrieve_project_context"

    @property
    def description(self) -> str:
        return (
            "Retrieve relevant code snippets from the current project. "
            "Searches the indexed project files to find related functions, "
            "routes, models, services, and middleware. Essential for understanding "
            "existing code before making modifications."
        )

    @property
    def parameters(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "query",
                "type": "string",
                "description": (
                    "What code are you looking for? Examples: "
                    "'login function', 'jwt middleware', "
                    "'user service', 'database connection setup'."
                ),
                "required": True,
            },
            {
                "name": "top_k",
                "type": "integer",
                "description": "Number of code snippets to return. Default is 5.",
                "required": False,
                "default": 5,
            },
            {
                "name": "file_filter",
                "type": "string",
                "description": (
                    "Filter results by file path substring. "
                    "Examples: 'controllers', 'routes', 'models', 'middleware'."
                ),
                "required": False,
            },
            {
                "name": "min_relevance",
                "type": "number",
                "description": (
                    "Maximum distance threshold for relevance filtering. "
                    "Lower = stricter. Default is 1.5."
                ),
                "required": False,
                "default": 1.5,
            },
        ]

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs["query"]
        top_k = kwargs.get("top_k", 5)
        file_filter = kwargs.get("file_filter")
        min_relevance = kwargs.get("min_relevance", 1.5)

        # Build metadata filter for file path
        where = None
        if file_filter:
            where = {"source_file": {"$contains": file_filter.strip()}}

        try:
            retriever = self._lazy_retriever

            # Check if collection has data
            stats = retriever.get_collection_stats(COLLECTION_PROJECT_CODE)
            if stats["count"] == 0:
                return ToolResult.ok(
                    "The project code collection is empty. "
                    "Index the project first using the 'index_project' tool, "
                    "then ingest the files into the vector store.",
                    match_count=0,
                )

            # Retrieve relevant code
            results = retriever.retrieve(
                collection=COLLECTION_PROJECT_CODE,
                query=query,
                top_k=top_k,
                where=where,
                min_relevance=min_relevance,
            )

            if not results:
                filter_msg = f" (file filter: '{file_filter}')" if file_filter else ""
                return ToolResult.ok(
                    f"No relevant code found for: '{query}'{filter_msg}",
                    match_count=0,
                )

            # Format with code-specific presentation
            output_parts = [f"=== Project Code Context ===\n"]

            for i, result in enumerate(results, 1):
                # Build header
                header_items = []
                if result.source:
                    header_items.append(f"File: {result.source}")
                if result.section:
                    header_items.append(f"Function: {result.section}")

                # Check for line number metadata
                start_line = result.metadata.get("start_line", "")
                end_line = result.metadata.get("end_line", "")
                if start_line:
                    line_info = f"L{start_line}"
                    if end_line:
                        line_info += f"-L{end_line}"
                    header_items.append(line_info)

                header = " | ".join(header_items) if header_items else f"Snippet {i}"
                score_str = f"(relevance: {result.score:.4f})"

                # Determine language for code block
                lang = result.metadata.get("language", "javascript")

                output_parts.append(
                    f"[{i}] {header} {score_str}\n"
                    f"```{lang}\n{result.content.strip()}\n```\n"
                )

            output = "\n".join(output_parts)

            return ToolResult.ok(
                output,
                match_count=len(results),
                collection=COLLECTION_PROJECT_CODE,
                top_score=results[0].score if results else 0,
            )

        except Exception as e:
            logger.error(f"Project context retrieval failed: {e}", exc_info=True)
            return ToolResult.fail(f"Project context retrieval failed: {str(e)}")
