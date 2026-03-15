"""
ChromaDB Retriever Module.
Core retrieval engine that manages connections to multiple Chroma collections
and provides a unified interface for all RAG retrieval tools.
"""
import logging
from typing import Dict, List, Any, Optional
from difflib import SequenceMatcher

from config.settings import settings
from rag.retrieval_result import RetrievalResult
from rag.vector_store.chroma_store import ChromaStore

logger = logging.getLogger(__name__)

# Default relevance threshold (Chroma L2 distance — lower = more relevant)
DEFAULT_RELEVANCE_THRESHOLD = 1.5

# Maximum total characters to return across all results
MAX_TOTAL_CONTEXT_LENGTH = 12_000

# Similarity ratio above which two snippets are considered duplicates
DEDUP_THRESHOLD = 0.85

# Collection names
COLLECTION_FRAMEWORK_DOCS = "framework_docs"
COLLECTION_PROJECT_CODE = "project_code"
COLLECTION_CODE_PATTERNS = "code_patterns"


class ChromaRetriever:
    """
    Core retrieval engine for the RAG pipeline.

    Manages lazy connections to three Chroma collections:
        - framework_docs: Node.js/Express/Postgres documentation
        - project_code: Current project source files
        - code_patterns: Curated backend implementation patterns

    Features:
        - Unified retrieve() interface for all collections
        - Relevance threshold filtering
        - Near-duplicate snippet deduplication
        - Total context length capping
        - Metadata-based filtering
    """

    def __init__(self, persist_directory: Optional[str] = None):
        """
        Initialize the retriever.

        Args:
            persist_directory: Path to ChromaDB persistence directory.
                             Defaults to settings.chroma_persist_dir.
        """
        self._persist_dir = persist_directory or settings.chroma_persist_dir
        self._stores: Dict[str, ChromaStore] = {}

    def _get_store(self, collection_name: str) -> ChromaStore:
        """
        Lazily initialize and cache a ChromaStore for the given collection.

        Args:
            collection_name: Name of the Chroma collection.

        Returns:
            ChromaStore instance connected to the collection.
        """
        if collection_name not in self._stores:
            logger.info(f"Initializing ChromaStore for collection: {collection_name}")
            self._stores[collection_name] = ChromaStore(
                persist_directory=self._persist_dir,
                collection_name=collection_name,
            )
        return self._stores[collection_name]

    def retrieve(
        self,
        collection: str,
        query: str,
        top_k: int = 5,
        where: Optional[Dict[str, Any]] = None,
        min_relevance: Optional[float] = None,
        max_total_chars: int = MAX_TOTAL_CONTEXT_LENGTH,
        deduplicate: bool = True,
    ) -> List[RetrievalResult]:
        """
        Retrieve relevant documents from a Chroma collection.

        Args:
            collection: Name of the collection to query.
            query: Natural language search query.
            top_k: Maximum number of results to return.
            where: ChromaDB metadata filter dict.
            min_relevance: Max distance threshold (lower = more relevant).
                          Defaults to DEFAULT_RELEVANCE_THRESHOLD.
            max_total_chars: Cap on total characters across all results.
            deduplicate: If True, remove near-duplicate snippets.

        Returns:
            List of RetrievalResult objects, sorted by relevance.
        """
        if min_relevance is None:
            min_relevance = DEFAULT_RELEVANCE_THRESHOLD

        store = self._get_store(collection)

        # Check if collection has any data
        stats = store.get_collection_stats()
        if stats["count"] == 0:
            logger.warning(f"Collection '{collection}' is empty.")
            return []

        # Query the vector store
        raw_results = store.search_with_filter(
            query=query,
            top_k=top_k * 2 if deduplicate else top_k,  # Fetch extra for dedup headroom
            where=where,
            min_relevance=min_relevance,
        )

        if not raw_results:
            return []

        # Convert to RetrievalResult objects
        results = []
        for raw in raw_results:
            result = RetrievalResult.from_chroma_result(
                document=raw["document"],
                metadata=raw.get("metadata", {}),
                distance=raw.get("distance", 0.0),
            )
            results.append(result)

        # Deduplicate near-identical snippets
        if deduplicate:
            results = self._deduplicate(results)

        # Trim to requested top_k
        results = results[:top_k]

        # Enforce total context length cap
        results = self._cap_total_length(results, max_total_chars)

        logger.info(
            f"Retrieved {len(results)} results from '{collection}' for query: '{query[:50]}...'"
        )

        return results

    def get_collection_stats(self, collection: str) -> Dict[str, Any]:
        """Get document count and name for a collection."""
        store = self._get_store(collection)
        return store.get_collection_stats()

    def _deduplicate(self, results: List[RetrievalResult]) -> List[RetrievalResult]:
        """
        Remove near-duplicate results based on content similarity.

        Keeps the result with the better (lower) score when duplicates are found.
        """
        if len(results) <= 1:
            return results

        unique = [results[0]]

        for candidate in results[1:]:
            is_duplicate = False
            for existing in unique:
                similarity = SequenceMatcher(
                    None,
                    candidate.content[:500],
                    existing.content[:500],
                ).ratio()
                if similarity > DEDUP_THRESHOLD:
                    is_duplicate = True
                    break
            if not is_duplicate:
                unique.append(candidate)

        if len(unique) < len(results):
            logger.debug(
                f"Deduplication removed {len(results) - len(unique)} duplicate snippets"
            )

        return unique

    def _cap_total_length(
        self, results: List[RetrievalResult], max_chars: int
    ) -> List[RetrievalResult]:
        """
        Cap the total content length across all results.

        Truncates or drops results that would exceed the limit.
        """
        capped = []
        total_chars = 0

        for result in results:
            content_len = len(result.content)

            if total_chars + content_len <= max_chars:
                capped.append(result)
                total_chars += content_len
            else:
                # Include a truncated version if there's room for at least 200 chars
                remaining = max_chars - total_chars
                if remaining >= 200:
                    truncated = RetrievalResult(
                        content=result.content[:remaining] + "\n... [truncated]",
                        source=result.source,
                        section=result.section,
                        tags=result.tags,
                        score=result.score,
                        metadata=result.metadata,
                    )
                    capped.append(truncated)
                break

        return capped

    def format_results_for_prompt(
        self, results: List[RetrievalResult], header: str = ""
    ) -> str:
        """
        Format a list of RetrievalResults into a single string for LLM prompt injection.

        Args:
            results: List of retrieval results.
            header: Optional header to prepend.

        Returns:
            Formatted context string ready for prompt injection.
        """
        if not results:
            return ""

        parts = []
        if header:
            parts.append(f"=== {header} ===\n")

        for i, result in enumerate(results, 1):
            parts.append(f"[{i}] {result.to_context_str()}\n")

        return "\n".join(parts)
