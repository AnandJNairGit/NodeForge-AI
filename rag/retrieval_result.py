"""
Retrieval Result Module.
Standardized result dataclass returned by all RAG retrieval operations.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional


@dataclass
class RetrievalResult:
    """
    Standardized result from a vector retrieval query.

    Attributes:
        content: The retrieved text snippet (documentation, code, or pattern).
        source: Source identifier (file path or document name).
        section: Section title, function name, or heading.
        tags: Category tags (e.g. ["express", "middleware", "auth"]).
        score: Relevance score (Chroma distance — lower = more relevant).
        metadata: Raw metadata passthrough from the vector store.
    """
    content: str
    source: str = ""
    section: str = ""
    tags: List[str] = field(default_factory=list)
    score: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_context_str(self) -> str:
        """
        Format this result as a context block for LLM prompt injection.

        Returns a clean, attributed snippet the LLM can reference.
        """
        parts = []

        # Header with source attribution
        header_parts = []
        if self.source:
            header_parts.append(f"Source: {self.source}")
        if self.section:
            header_parts.append(f"Section: {self.section}")
        if self.tags:
            header_parts.append(f"Tags: {', '.join(self.tags)}")

        if header_parts:
            parts.append(" | ".join(header_parts))
            parts.append("-" * 40)

        # Content body
        parts.append(self.content.strip())

        return "\n".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a dictionary."""
        return {
            "content": self.content,
            "source": self.source,
            "section": self.section,
            "tags": self.tags,
            "score": self.score,
            "metadata": self.metadata,
        }

    @classmethod
    def from_chroma_result(cls, document: str, metadata: Dict[str, Any], distance: float) -> "RetrievalResult":
        """
        Factory method to create a RetrievalResult from a raw ChromaDB result.

        Args:
            document: The text content from Chroma.
            metadata: The metadata dict from Chroma.
            distance: The distance score from Chroma (lower = more similar).
        """
        return cls(
            content=document,
            source=metadata.get("source_file", metadata.get("source", "")),
            section=metadata.get("section_name", metadata.get("function_name", "")),
            tags=[t.strip() for t in metadata.get("tags", "").split(",") if t.strip()],
            score=distance,
            metadata=metadata,
        )

    def __repr__(self) -> str:
        preview = self.content[:80].replace("\n", " ") + "..." if len(self.content) > 80 else self.content.replace("\n", " ")
        return f"<RetrievalResult source='{self.source}' score={self.score:.4f} content='{preview}'>"
