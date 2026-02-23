"""Abstract base tool and shared I/O models.

All tools implement BaseTool and use ToolInput/ToolOutput for validation.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ToolInput(BaseModel):
    """Base input model — all tool inputs extend this."""

    patient_id: str = Field(description="FHIR Patient UUID")


class ToolOutput(BaseModel):
    """Base output model — all tools return this shape."""

    tool_name: str
    success: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    source_references: list[str] = Field(
        default_factory=list,
        description="FHIR resource IDs or external references for citation",
    )


class BaseTool(ABC):
    """Abstract base class for all triage tools.

    Subclasses implement _execute() with their specific logic.
    The public execute() method wraps _execute() with error handling.
    """

    name: str = "base_tool"

    @abstractmethod
    async def _execute(self, tool_input: ToolInput) -> ToolOutput:
        """Implement tool-specific logic. Override in subclasses."""
        ...

    async def execute(self, tool_input: ToolInput) -> ToolOutput:
        """Execute the tool with error handling wrapper.

        Catches all exceptions and returns a ToolOutput with success=False
        rather than propagating errors up the graph.
        """
        try:
            return await self._execute(tool_input)
        except Exception as e:
            logger.exception("Tool %s failed: %s", self.name, str(e))
            return ToolOutput(
                tool_name=self.name,
                success=False,
                error=f"{type(e).__name__}: {e}",
            )
