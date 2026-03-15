"""
RAG Module.
Retrieval-Augmented Generation pipeline for the AI coding agent.

Components:
    - embeddings: FastEmbed-based embedding generation
    - retriever: ChromaDB-backed retrieval engine
    - retrieval_result: Standardized result dataclass
    - vector_store: ChromaDB vector store abstraction
"""
from rag.retrieval_result import RetrievalResult
from rag.retriever import ChromaRetriever

__all__ = ["RetrievalResult", "ChromaRetriever"]
