import os
from pathlib import Path
from typing import Dict, List, Optional, Set
from app.repo_intelligence.ast_parser import FileParsedManifest, parse_python_file
from app.repo_intelligence.dependency_graph import DependencyGraph
from app.repo_intelligence.search import BM25CodeSearch
from app.core.logging import logger

IGNORED_DIRECTORIES: Set[str] = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    ".mypy_cache",
    ".ruff_cache",
    ".idea",
    ".vscode",
}

IGNORED_EXTENSIONS: Set[str] = {
    ".pyc",
    ".pyo",
    ".pyd",
    ".png",
    ".jpg",
    ".jpeg",
    ".svg",
    ".lock",
    ".tar",
    ".gz",
    ".zip",
    ".sqlite3",
    ".db",
}


class RepositoryIndex:
    def __init__(self, root_path: str) -> None:
        self.root_path = Path(root_path).resolve()
        self.manifests: Dict[str, FileParsedManifest] = {}
        self.raw_files: Dict[str, str] = {}
        self.dependency_graph = DependencyGraph()
        self.search_engine = BM25CodeSearch()

    def build_index(self) -> None:
        """Walks the directory and indexes files."""
        logger.info("starting_repository_indexing", root=str(self.root_path))
        count = 0

        for current_root, dirs, files in os.walk(self.root_path):
            # In-place prune ignored directories
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRECTORIES]

            for file in files:
                ext = Path(file).suffix.lower()
                if ext in IGNORED_EXTENSIONS:
                    continue

                full_path = Path(current_root) / file
                rel_path = str(full_path.relative_to(self.root_path))

                try:
                    # Skip files larger than 1MB to avoid memory bloat
                    if full_path.stat().st_size > 1_000_000:
                        continue

                    content = full_path.read_text(encoding="utf-8", errors="replace")
                    self.raw_files[rel_path] = content
                    self.search_engine.index_document(rel_path, content)

                    if ext == ".py":
                        manifest = parse_python_file(rel_path, content)
                        self.manifests[rel_path] = manifest
                        self.dependency_graph.register_manifest(manifest)

                    count += 1
                except Exception as ex:
                    logger.warn("failed_to_index_file", file=rel_path, error=str(ex))

        logger.info("repository_indexing_completed", indexed_files=count)

    def get_file_content(self, rel_path: str) -> Optional[str]:
        return self.raw_files.get(rel_path)

    def get_structure_outline(self) -> List[str]:
        """Generates a compressed high-level structural outline of all python modules."""
        outline = []
        for path, manifest in sorted(self.manifests.items()):
            symbols = []
            for cls in manifest.classes:
                method_names = [m.name for m in cls.methods]
                symbols.append(f"class {cls.name}({', '.join(cls.base_classes)}) [{', '.join(method_names)}]")
            for fn in manifest.functions:
                symbols.append(f"def {fn.name}()")

            symbol_summary = f" -> {'; '.join(symbols)}" if symbols else ""
            outline.append(f"- {path} ({manifest.raw_loc} LOC){symbol_summary}")
        return outline