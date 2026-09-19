from typing import Dict, List
from app.tools.base import BaseEngineeringTool, ToolExecutionContext
from app.tools.file_tools import ApplyPatchTool, ListDirectoryTool, ReadFileTool, WriteFileTool
from app.tools.git_tools import GitCommitTool, GitCreateBranchTool, GitDiffTool, GitStatusTool


class ToolRegistry:
    """Instantiates and enforces role-specific tool matrices bound to a workspace context."""

    def __init__(self, context: ToolExecutionContext) -> None:
        self.context = context
        # Instantiate master inventory bound to current workspace context
        self._all_tools: Dict[str, BaseEngineeringTool] = {
            "read_file": ReadFileTool(context=context),
            "write_file": WriteFileTool(context=context),
            "apply_patch": ApplyPatchTool(context=context),
            "list_directory": ListDirectoryTool(context=context),
            "git_status": GitStatusTool(context=context),
            "git_diff": GitDiffTool(context=context),
            "git_create_branch": GitCreateBranchTool(context=context),
            "git_commit": GitCommitTool(context=context),
        }

    def get_tools_for_role(self, role: str) -> List[BaseEngineeringTool]:
        role_key = role.lower().strip()

        permission_map: Dict[str, List[str]] = {
            "product_analyst": ["read_file", "list_directory"],
            "software_architect": ["read_file", "list_directory", "git_status"],
            "software_developer": [
                "read_file",
                "write_file",
                "apply_patch",
                "list_directory",
                "git_status",
                "git_diff",
            ],
            "repair_engineer": [
                "read_file",
                "write_file",
                "apply_patch",
                "git_diff",
            ],
            "qa_engineer": ["read_file", "list_directory", "write_file"],
            "security_reviewer": ["read_file", "list_directory", "git_diff"],
            "code_reviewer": ["read_file", "git_diff", "git_status"],
            "release_engineer": [
                "git_status",
                "git_diff",
                "git_create_branch",
                "git_commit",
            ],
        }

        allowed_names = permission_map.get(role_key)
        if not allowed_names:
            raise ValueError(f"Unknown agent role '{role}' requested from ToolRegistry.")

        return [self._all_tools[name] for name in allowed_names]