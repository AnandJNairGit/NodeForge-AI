"""
ChromaDB Vector Store Implementation.
"""
import os
import chromadb
from typing import List, Dict, Any
from .base_store import VectorStore
import logging
from rag.embeddings import FastEmbedFunction

logger = logging.getLogger(__name__)

class ChromaStore(VectorStore):
    """
    VectorStore implementation using ChromaDB.
    Persists data to vector_db/chroma.
    """
    def __init__(self, persist_directory: str = "vector_db/chroma", collection_name: str = "project_index"):
        """
        Initialize the ChromaDB client and collection.
        
        Args:
            persist_directory (str): The path to store ChromaDB data.
            collection_name (str): The name of the collection to use.
        """
        # Ensure the directory exists
        os.makedirs(persist_directory, exist_ok=True)
        
        logger.info(f"Initializing ChromaDB store at {persist_directory}")
        # Initialize the persistent client
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # Initialize lightweight embedding function
        self.embedding_function = FastEmbedFunction()
        
        # Get or create the collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.embedding_function
        )
        
    def add_documents(self, documents: List[str], metadata: List[Dict[str, Any]] = None, ids: List[str] = None) -> None:
        """Add documents to the ChromaDB collection."""
        if not documents:
            logger.warning("No documents provided to add_documents.")
            return
            
        # Auto-generate IDs if not provided
        if not ids:
            ids = [f"doc_{i}" for i in range(len(documents))]
            
        # Handle metadata gracefully
        if not metadata:
            metadata = [{} for _ in documents]
            
        logger.debug(f"Adding {len(documents)} documents to ChromaDB.")
        self.collection.add(
            documents=documents,
            metadatas=metadata,
            ids=ids
        )
        
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search the ChromaDB collection for relevant documents."""
        logger.debug(f"Searching for '{query}' (top_k={top_k})")
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        # Format the output into a consistent shape
        formatted_results = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
            distances = results["distances"][0] if "distances" in results else [0] * len(docs)
            ids = results["ids"][0] if "ids" in results else []
            
            for doc, meta, dist, doc_id in zip(docs, metas, distances, ids):
                formatted_results.append({
                    "id": doc_id,
                    "document": doc,
                    "metadata": meta,
                    "distance": dist
                })
                
        return formatted_results
