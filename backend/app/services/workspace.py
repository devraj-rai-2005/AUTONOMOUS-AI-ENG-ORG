from pathlib import Path
import git
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()


class WorkspaceService:
    @staticmethod
    def provision_workspace(task_id: str, repo_url: str, branch: str = "main") -> Path:
        """Provisions a local workspace directory and clones the repository if needed."""
        workspace_dir = Path(settings.WORKSPACE_BASE_PATH) / task_id
        workspace_dir.mkdir(parents=True, exist_ok=True)

        git_dir = workspace_dir / ".git"
        if not git_dir.exists():
            logger.info("cloning_repository", repo_url=repo_url, target=str(workspace_dir))
            try:
                git.Repo.clone_from(repo_url, workspace_dir, branch=branch, depth=50)
            except Exception as ex:
                logger.warn("shallow_clone_failed_attempting_local_init", error=str(ex))
                repo = git.Repo.init(workspace_dir)
                readme = workspace_dir / "README.md"
                if not readme.exists():
                    readme.write_text(f"# Workspace initialized for {task_id}\n", encoding="utf-8")
                repo.index.add(["README.md"])
                author = git.Actor("AI Engine", "bot@ai-eng.org")
                repo.index.commit("Initial workspace commit", author=author, committer=author)

        return workspace_dir