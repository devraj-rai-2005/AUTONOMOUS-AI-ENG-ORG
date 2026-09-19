import os
import git
import httpx
from typing import Optional, Dict, Any
from app.core.config import get_settings
from app.core.telemetry import logger

settings = get_settings()

class GitHubReleaseService:
    def __init__(self, workspace_path: str, repo_url: str):
        self.workspace_path = workspace_path
        self.repo_url = repo_url.rstrip("/")
        self.token = (
            getattr(settings, "EFFECTIVE_GITHUB_TOKEN", None)
            or getattr(settings, "GITHUB_ACCESS_TOKEN", None)
            or getattr(settings, "GITHUB_TOKEN", None)
            or os.getenv("GITHUB_ACCESS_TOKEN", "")
            or os.getenv("GITHUB_TOKEN", "") )


    def _extract_repo_nwo(self) -> Optional[str]:
        """Extracts owner/repo from URL."""
        parts = self.repo_url.replace(".git", "").split("/")
        if len(parts) >= 2:
            return f"{parts[-2]}/{parts[-1]}"
        return None

    def commit_and_push(self, branch_name: str, commit_message: str) -> None:
        """Stages all changes, creates a commit, and pushes to remote."""
        repo = git.Repo(self.workspace_path)
        
        # Ensure working on task branch
        try:
            repo.git.checkout(branch_name)
        except Exception:
            repo.git.checkout("-b", branch_name)

        # Stage and commit
        repo.git.add("-A")
        if repo.is_dirty(untracked_files=True):
            repo.index.commit(commit_message)

        # Push to remote if token is provided
        if self.token:
            # Inject token into remote URL for auth
            owner_repo = self._extract_repo_nwo()
            if owner_repo:
                authed_url = f"https://x-access-token:{self.token}@github.com/{owner_repo}.git"
                repo.git.push(authed_url, branch_name, force=True)
            else:
                repo.git.push("origin", branch_name, force=True)

    async def create_pull_request(
        self,
        title: str,
        body: str,
        head_branch: str,
        base_branch: str = "main",
    ) -> str:
        """Calls GitHub REST API to create a Pull Request."""
        owner_repo = self._extract_repo_nwo()
        if not owner_repo or not self.token:
            logger.warn("github_token_missing_skipping_api_call", owner_repo=owner_repo)
            return f"{self.repo_url}/compare/{base_branch}...{head_branch}"

        url = f"https://api.github.com/repos/{owner_repo}/pulls"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }
        payload = {
            "title": title,
            "body": body,
            "head": head_branch,
            "base": base_branch,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code == 201:
                pr_data = resp.json()
                return pr_data.get("html_url", "")
            else:
                logger.error("github_pr_api_failed", status=resp.status_code, body=resp.text)
                return f"{self.repo_url}/compare/{base_branch}...{head_branch}"