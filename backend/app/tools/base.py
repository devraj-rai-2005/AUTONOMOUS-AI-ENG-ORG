import os
from pathlib import Path
from typing import Optional
from langchain.tools import BaseTool
from pydantic import BaseModel, ConfigDict, Field


class WorkspaceSecurityError(PermissionError):
    """Raised when an operation attempts to escape the designated workspace boundary."""
    pass


class ToolExecutionContext(BaseModel):
    """Execution context injected into every tool call."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    task_id: str
    workspace_root: Path
    author_name: str = "AI Software Engineer"
    author_email: str = "bot@ai-eng.org"

    def resolve_safe_path(self, relative_path: str) -> Path:
        """
        Resolves a path relative to the workspace root.
        Enforces strict path traversal defenses against parent references and symlink escapes.
        """
        # Strip leading slashes to prevent root-relative override
        clean_rel = relative_path.lstrip("/\\")
        target = (self.workspace_root / clean_rel).resolve()

        # Workspace root must also be resolved to resolve real symlinks
        canonical_root = self.workspace_root.resolve()

        try:
            # relative_to raises ValueError if target is not inside canonical_root
            target.relative_to(canonical_root)
        except ValueError:
            raise WorkspaceSecurityError(
                f"Path traversal violation: Target '{relative_path}' resolves to '{target}', "
                f"which is outside of the workspace jail '{canonical_root}'."
            )

        return target


class BaseEngineeringTool(BaseTool):
    """Base class for all engineering tools requiring workspace isolation."""
    context: ToolExecutionContext = Field(..., exclude=True)