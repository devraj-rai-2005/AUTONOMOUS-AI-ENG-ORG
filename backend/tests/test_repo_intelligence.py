import tempfile
from pathlib import Path
import pytest
from app.repo_intelligence.ast_parser import parse_python_file
from app.repo_intelligence.indexer import RepositoryIndex
from app.repo_intelligence.context_builder import ContextBuilder
from app.repo_intelligence.search import tokenize_code


def test_ast_parser_extracts_classes_functions_and_imports():
    code = '''
from fastapi import FastAPI, Depends
from app.models import User

class AuthService:
    """Manages authentication tokens and sessions."""
    def __init__(self, secret_key: str):
        self.secret_key = secret_key

    async def authenticate_user(self, username: str, password_hash: str) -> bool:
        return True

def create_access_token(data: dict) -> str:
    return "token"
'''
    manifest = parse_python_file("auth/service.py", code)
    assert manifest.parse_error is None
    assert manifest.raw_loc == 16
    assert len(manifest.classes) == 1
    assert len(manifest.functions) == 1

    # Class details
    auth_cls = manifest.classes[0]
    assert auth_cls.name == "AuthService"
    assert auth_cls.docstring == "Manages authentication tokens and sessions."
    assert len(auth_cls.methods) == 2
    assert auth_cls.methods[1].name == "authenticate_user"
    assert auth_cls.methods[1].is_async is True
    assert auth_cls.methods[1].return_type == "bool"

    # Function details
    fn = manifest.functions[0]
    assert fn.name == "create_access_token"
    assert fn.return_type == "str"


def test_code_tokenizer_handles_camel_and_snake_case():
    tokens = tokenize_code("OAuth2PasswordBearer token_lookup_service")
    assert "oauth2" in tokens
    assert "password" in tokens
    assert "bearer" in tokens
    assert "token" in tokens
    assert "lookup" in tokens
    assert "service" in tokens


def test_repository_indexing_and_context_builder():
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)

        # Create mock repository structure
        (root / "core").mkdir()
        (root / "auth").mkdir()

        (root / "core" / "config.py").write_text(
            'class Settings:\n    SECRET_KEY = "supersecret"\n    ALGORITHM = "HS256"\n'
        )
        (root / "auth" / "jwt.py").write_text(
            'from core.config import Settings\n\ndef encode_token(payload: dict) -> str:\n    return "encoded"\n'
        )
        (root / "main.py").write_text(
            'from auth.jwt import encode_token\n\ndef app():\n    return encode_token({})\n'
        )

        index = RepositoryIndex(str(root))
        index.build_index()

        assert len(index.raw_files) == 3
        assert "core/config.py" in index.manifests
        assert "auth/jwt.py" in index.manifests

        # Search verification
        matches = index.search_engine.search("encode_token JWT secret", top_k=2)
        assert len(matches) > 0
        matched_paths = [m.file_path for m in matches]
        assert "auth/jwt.py" in matched_paths

        # Context Builder verification
        builder = ContextBuilder(index, max_token_budget=4000)
        context = builder.build_context(
            user_request="Add refresh token support to auth JWT",
            target_file_candidates=["auth/jwt.py"],
        )

        assert any(f["path"] == "auth/jwt.py" for f in context.primary_files)
        assert context.estimated_tokens > 0
        assert context.estimated_tokens < 4000