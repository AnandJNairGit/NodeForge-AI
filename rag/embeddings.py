"""
Embeddings Management Module.
Implements a lightweight embedding function utilizing FastEmbed.
"""
from typing import List
from fastembed import TextEmbedding

class FastEmbedFunction:
    """
    Embedding function compatible with ChromaDB using fastembed.
    """
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5"):
        self.model = TextEmbedding(model_name)
        
    def __call__(self, input: List[str]) -> List[List[float]]:
        # FastEmbed returns a generator of numpy arrays, we convert it to list of list of floats
        embeddings_generator = self.model.embed(input)
        return [embedding.tolist() for embedding in embeddings_generator]
