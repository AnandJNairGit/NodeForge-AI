"""
ChromaDB Vector Store Implementation.
Enhanced with metadata filtering, relevance thresholds, and collection stats.
"""
import os
import chromadb
from typing import List, Dict, Any, Optional
from .base_store import VectorStore
import logging
from rag.embeddings import FastEmbedFunction

logger = logging.getLogger(__name__)


class ChromaStore(VectorStore):
    """
    VectorStore implementation using ChromaDB.
    Persists data to vector_db/chroma.

    Supports:
        - Basic similarity search
        - Metadata-filtered search
        - Relevance threshold filtering
        - Collection statistics
    """

    def __init__(self, persist_directory: str = "vector_db/chroma", collection_name: str = "project_index"):
        """
        Initialize the ChromaDB client and collection.

        Args:
            persist_directory: The path to store ChromaDB data.
            collection_name: The name of the collection to use.
        """
        os.makedirs(persist_directory, exist_ok=True)

        logger.info(f"Initializing ChromaDB store at {persist_directory}")
        self.client = chromadb.PersistentClient(path=persist_directory)

        # Initialize lightweight embedding function
        self.embedding_function = FastEmbedFunction()

        # Get or create the collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_function
        )

    def add_documents(
        self,
        documents: List[str],
        metadata: List[Dict[str, Any]] = None,
        ids: List[str] = None,
    ) -> None:
        """Add documents to the ChromaDB collection."""
        if not documents:
            logger.warning("No documents provided to add_documents.")
            return

        # Auto-generate IDs if not provided
        if not ids:
            existing_count = self.collection.count()
            ids = [f"doc_{existing_count + i}" for i in range(len(documents))]

        # Handle metadata gracefully
        if not metadata:
            metadata = [{} for _ in documents]

        # ChromaDB requires metadata values to be str, int, float, or bool
        sanitized_metadata = []
        for meta in metadata:
            sanitized = {}
            for k, v in meta.items():
                if isinstance(v, (str, int, float, bool)):
                    sanitized[k] = v
                elif isinstance(v, list):
                    sanitized[k] = ", ".join(str(item) for item in v)
                elif v is None:
                    sanitized[k] = ""
                else:
                    sanitized[k] = str(v)
            sanitized_metadata.append(sanitized)

        logger.debug(f"Adding {len(documents)} documents to ChromaDB.")
        self.collection.add(
            documents=documents,
            metadatas=sanitized_metadata,
            ids=ids,
        )

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search the ChromaDB collection for relevant documents."""
        return self.search_with_filter(query=query, top_k=top_k)

    def search_with_filter(
        self,
        query: str,
        top_k: int = 5,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None,
        min_relevance: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search with optional metadata filtering and relevance threshold.

        Args:
            query: The search query text.
            top_k: Maximum number of results to return.
            where: ChromaDB metadata filter (e.g. {"tags": {"$contains": "express"}}).
            where_document: ChromaDB document content filter.
            min_relevance: Maximum distance threshold (lower distance = more relevant).
                           Results with distance > min_relevance are filtered out.

        Returns:
            List of result dicts with keys: id, document, metadata, distance.
        """
        logger.debug(f"Searching for '{query}' (top_k={top_k}, where={where})")

        # Build query kwargs
        query_kwargs: Dict[str, Any] = {
            "query_texts": [query],
            "n_results": top_k,
        }
        if where:
            query_kwargs["where"] = where
        if where_document:
            query_kwargs["where_document"] = where_document

        try:
            results = self.collection.query(**query_kwargs)
        except Exception as e:
            logger.error(f"ChromaDB query failed: {e}")
            return []

        # Format the output
        formatted_results = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
            distances = results["distances"][0] if "distances" in results else [0.0] * len(docs)
            ids = results["ids"][0] if "ids" in results else []

            for doc, meta, dist, doc_id in zip(docs, metas, distances, ids):
                # Apply relevance threshold
                if min_relevance is not None and dist > min_relevance:
                    continue

                formatted_results.append({
                    "id": doc_id,
                    "document": doc,
                    "metadata": meta,
                    "distance": dist,
                })

        return formatted_results

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the current collection.

        Returns:
            Dict with count, name, and metadata.
        """
        return {
            "name": self.collection.name,
            "count": self.collection.count(),
        }

    def delete_collection(self) -> None:
        """Delete the current collection entirely."""
        logger.warning(f"Deleting collection: {self.collection.name}")
        self.client.delete_collection(self.collection.name)

    def clear_collection(self) -> None:
        """Remove all documents from the collection without deleting it."""
        count = self.collection.count()
        if count > 0:
            # Get all IDs and delete them
            all_data = self.collection.get()
            if all_data and all_data["ids"]:
                self.collection.delete(ids=all_data["ids"])
            logger.info(f"Cleared {count} documents from {self.collection.name}")
