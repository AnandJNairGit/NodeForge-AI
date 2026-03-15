"""
Tool Result Module.
Standardized response model returned by every tool execution.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class ToolResult:
    """
    Standardized result returned by every tool after execution.

    Attributes:
        success: Whether the tool executed without errors.
        output: The textual content the LLM reads back.
        error: Error message if the tool failed.
        metadata: Optional extra data (e.g. line count, file size, exit code).
    """
    success: bool
    output: str = ""
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a dictionary for JSON transmission."""
        result = {
            "success": self.success,
            "output": self.output,
        }
        if self.error:
            result["error"] = self.error
        if self.metadata:
            result["metadata"] = self.metadata
        return result

    def __str__(self) -> str:
        if self.success:
            return self.output
        return f"Error: {self.error}"

    @classmethod
    def ok(cls, output: str, **metadata) -> "ToolResult":
        """Convenience constructor for a successful result."""
        return cls(success=True, output=output, metadata=metadata)

    @classmethod
    def fail(cls, error: str, **metadata) -> "ToolResult":
        """Convenience constructor for a failed result."""
        return cls(success=False, error=error, metadata=metadata)
