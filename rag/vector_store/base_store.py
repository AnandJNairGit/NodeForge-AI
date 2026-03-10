"""
Abstract Base Class for Vector Stores.
Defines the interface that all specific implementations must follow.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class VectorStore(ABC):
    """
    Base interface for vector database operations.
    """
    
    @abstractmethod
    def add_documents(self, documents: List[str], metadata: List[Dict[str, Any]] = None, ids: List[str] = None) -> None:
        """
        Add documents to the vector store.
        
        Args:
            documents (List[str]): List of text documents to index.
            metadata (List[Dict[str, Any]], optional): List of metadata dicts corresponding to documents.
            ids (List[str], optional): List of unique IDs for the documents.
        """
        pass
        
    @abstractmethod
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for documents similar to the query.
        
        Args:
            query (str): The search string.
            top_k (int): Number of most similar results to return.
            
        Returns:
            List[Dict[str, Any]]: List of retrieved documents with similarity scores and metadata.
        """
        pass
