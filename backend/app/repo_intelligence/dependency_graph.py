from collections import defaultdict
from typing import Dict, List, Set
from app.repo_intelligence.ast_parser import FileParsedManifest


class DependencyGraph:
    """Tracks intra-project module imports and dependent reverse references."""

    def __init__(self) -> None:
        # module_path -> set of imported module paths
        self.forward_dependencies: Dict[str, Set[str]] = defaultdict(set)
        # module_path -> set of modules that import this module
        self.reverse_dependencies: Dict[str, Set[str]] = defaultdict(set)
        # symbol_name -> list of files defining it
        self.symbol_definition_map: Dict[str, List[str]] = defaultdict(list)

    def register_manifest(self, manifest: FileParsedManifest) -> None:
        file_path = manifest.file_path

        # Record exported symbols
        for cls in manifest.classes:
            self.symbol_definition_map[cls.name].append(file_path)
            for m in cls.methods:
                self.symbol_definition_map[f"{cls.name}.{m.name}"].append(file_path)

        for fn in manifest.functions:
            self.symbol_definition_map[fn.name].append(file_path)

        # Record dependencies via imports
        for imp in manifest.imports:
            normalized_source = self._normalize_import_to_path(file_path, imp.source)
            if normalized_source:
                self.forward_dependencies[file_path].add(normalized_source)
                self.reverse_dependencies[normalized_source].add(file_path)

    def _normalize_import_to_path(self, current_file: str, import_source: str) -> str:
        """Converts dotted Python module notation to standard file path approximation."""
        if not import_source:
            return ""
        path_candidate = import_source.replace(".", "/")
        if not path_candidate.endswith(".py"):
            path_candidate += ".py"
        return path_candidate

    def get_dependents(self, file_path: str) -> Set[str]:
        """Returns all files that directly depend on (import) the specified file."""
        return self.reverse_dependencies.get(file_path, set())

    def get_dependencies(self, file_path: str) -> Set[str]:
        """Returns all files imported directly by the specified file."""
        return self.forward_dependencies.get(file_path, set())

    def find_symbol_definitions(self, symbol_name: str) -> List[str]:
        """Finds files containing the exact symbol definition."""
        return self.symbol_definition_map.get(symbol_name, [])