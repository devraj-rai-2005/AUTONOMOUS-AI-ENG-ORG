from pathlib import Path
from typing import Optional, Type
import git
from pydantic import BaseModel, Field
from app.tools.base import BaseEngineeringTool


# --- Schemas ---

class GitStatusInput(BaseModel):
    pass


class GitDiffInput(BaseModel):
    staged: bool = Field(False, description="If True, inspects staged changes. If False, inspects working tree changes.")


class GitCreateBranchInput(BaseModel):
    branch_name: str = Field(..., description="Name of the new git branch to create and check out.")


class GitCommitInput(BaseModel):
    message: str = Field(..., description="Descriptive git commit message.")
    stage_all: bool = Field(True, description="Whether to automatically stage modified and untracked files.")


# --- Tools ---

class GitStatusTool(BaseEngineeringTool):
    name: str = "git_status"
    description: str = "Inspects the current Git status: modified, staged, and untracked files."
    args_schema: Type[BaseModel] = GitStatusInput

    def _run(self) -> str:
        try:
            repo = git.Repo(self.context.workspace_root)
            untracked = repo.untracked_files
            changed = [item.a_path for item in repo.index.diff(None)]
            staged = [item.a_path for item in repo.index.diff("HEAD")]

            report = [
                f"On branch: {repo.active_branch.name}",
                f"Staged changes: {len(staged)} files ({', '.join(staged) if staged else 'none'})",
                f"Unstaged modifications: {len(changed)} files ({', '.join(changed) if changed else 'none'})",
                f"Untracked files: {len(untracked)} files ({', '.join(untracked) if untracked else 'none'})",
            ]
            return "\n".join(report)
        except Exception as ex:
            return f"Error executing git status: {str(ex)}"



class GitDiffTool(BaseEngineeringTool):
    name: str = "git_diff"
    description: str = "Returns the unified diff of current code changes in the repository."
    args_schema: Type[BaseModel] = GitDiffInput

    def _run(self, staged: bool = False) -> str:
        try:
            repo = git.Repo(self.context.workspace_root)
            if staged:
                diff = repo.git.diff("--cached")
            else:
                # Stage intent-to-add so newly created/untracked files appear in git diff
                try:
                    repo.git.add("-N", "--all")
                except Exception:
                    pass
                diff = repo.git.diff()
            
            # Fallback for newly created files if git add -N wasn't sufficient
            if not diff.strip() and repo.untracked_files:
                diff_parts = []
                for untracked in repo.untracked_files:
                    full_path = self.context.workspace_root / untracked
                    if full_path.is_file():
                        try:
                            content = full_path.read_text(encoding="utf-8")
                            diff_parts.append(f"diff --git a/{untracked} b/{untracked}\nnew file mode 100644\n--- /dev/null\n+++ b/{untracked}\n@@ -0,0 +1 @@\n{content}")
                        except Exception:
                            continue
                if diff_parts:
                    diff = "\n\n".join(diff_parts)

            return diff if diff.strip() else "(no changes)"
        except Exception as ex:
            return f"Error executing git diff: {str(ex)}"



class GitCreateBranchTool(BaseEngineeringTool):
    name: str = "git_create_branch"
    description: str = "Creates and checks out a new branch for the task."
    args_schema: Type[BaseModel] = GitCreateBranchInput

    def _run(self, branch_name: str) -> str:
        try:
            repo = git.Repo(self.context.workspace_root)
            # Sanitize branch name: reject whitespace or invalid ref characters
            clean_branch = branch_name.strip().replace(" ", "-")
            new_branch = repo.create_head(clean_branch)
            new_branch.checkout()
            return f"Switched to new branch '{clean_branch}'."
        except Exception as ex:
            return f"Error creating branch '{branch_name}': {str(ex)}"


class GitCommitTool(BaseEngineeringTool):
    name: str = "git_commit"
    description: str = "Stages modifications and commits them with an author identity."
    args_schema: Type[BaseModel] = GitCommitInput

    def _run(self, message: str, stage_all: bool = True) -> str:
        try:
            repo = git.Repo(self.context.workspace_root)
            if stage_all:
                repo.git.add(A=True)

            if not repo.index.diff("HEAD") and not repo.untracked_files:
                return "Commit skipped: Working tree is clean, no changes staged."

            author = git.Actor(self.context.author_name, self.context.author_email)
            commit = repo.index.commit(message, author=author, committer=author)
            return f"Successfully created commit {commit.hexsha[:7]}: '{message}'"
        except Exception as ex:
            return f"Error executing commit: {str(ex)}"