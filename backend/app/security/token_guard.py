from pathlib import Path
from typing import Dict
from app.core.config import get_settings

settings = get_settings()


class GitTokenGuard:
    """Manages secure Git credential injection without writing credentials to repository disk."""

    @staticmethod
    def get_git_auth_env(token: str | None = None) -> Dict[str, str]:
        """
        Builds an ephemeral environment dict using GIT_CONFIG_PARAMETERS.
        Injects the Authorization header into HTTP requests in-memory.
        """
        auth_token = token or settings.GITHUB_ACCESS_TOKEN
        if not auth_token:
            return {}

        # Use GIT_CONFIG_PARAMETERS to configure HTTP authorization in-memory
        # Format: 'http.extraHeader="AUTHORIZATION: basic <token>"'
        return {
            "GIT_TERMINAL_PROMPT": "0",  # Prevent blocking interactive prompts
            "GIT_ASKPASS": "echo",        # Prevent GUI credential helper spawns
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "http.extraHeader",
            "GIT_CONFIG_VALUE_0": f"Authorization: Bearer {auth_token}",
        }

    @staticmethod
    def sanitize_repo_url(repo_url: str) -> str:
        """Strips embedded basic-auth tokens from git clone URLs."""
        # e.g., https://oauth2:ghp_xxx@github.com/org/repo.git -> https://github.com/org/repo.git
        import re
        return re.sub(r"://[^@]+@", "://", repo_url)