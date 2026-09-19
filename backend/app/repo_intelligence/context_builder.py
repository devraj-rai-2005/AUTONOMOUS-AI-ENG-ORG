from dataclasses import dataclass
from typing import List, Set
from app.repo_intelligence.indexer import RepositoryIndex
from app.security.sanitizer import wrap_untrusted_context


@dataclass
class TargetedContext:
    primary_files: List[dict]  # {"path": str, "content": str}
    related_signatures: List[dict]  # {"path": str, "signatures": str}
    dependency_graph_summary: List[str]
    estimated_tokens: int


class ContextBuilder:
    """Constructs token-optimized, security-isolated context packets for agent consumption."""

    def __init__(self, index: RepositoryIndex, max_token_budget: int = 8000) -> None:
        self.index = index
        self.max_token_budget = max_token_budget

    def _approximate_tokens(self, text: str) -> int:
        # Rough heuristic: 1 token ≈ 4 characters
        return len(text) // 4

    def build_context(self, user_request: str, target_file_candidates: List[str]) -> TargetedContext:
        budget_remaining = self.max_token_budget
        selected_primary_files = []
        selected_signatures = []
        dependency_summaries = []
        visited_files: Set[str] = set()

        # 1. Search for additional relevant files based on user query tokens
        search_results = self.index.search_engine.search(user_request, top_k=5)
        top_queried_files = [res.file_path for res in search_results]

        # Prioritize explicitly targeted files first, followed by top search matches
        priority_files = list(dict.fromkeys(target_file_candidates + top_queried_files))

        # 2. Add Primary Files (Full Content Wrapped with Boundary Delimiters)
        for path in priority_files:
            if path in visited_files:
                continue

            content = self.index.get_file_content(path)
            if not content:
                continue

            # Enforce prompt injection boundary markers around untrusted repo source
            safe_wrapped_content = wrap_untrusted_context(file_path=path, raw_content=content)
            tokens = self._approximate_tokens(safe_wrapped_content)

            # Reserve a 1500 token buffer for AST signatures, graph summary, and prompt instructions
            if budget_remaining - tokens < 1500:
                continue

            selected_primary_files.append({"path": path, "content": safe_wrapped_content})
            budget_remaining -= tokens
            visited_files.add(path)

            # Discover first-degree dependencies
            deps = self.index.dependency_graph.get_dependencies(path)
            dependents = self.index.dependency_graph.get_dependents(path)
            if deps or dependents:
                dependency_summaries.append(
                    f"Module `{path}` imports: {list(deps)[:4]}; referenced by: {list(dependents)[:4]}"
                )

        # 3. Add Signatures & Skeleton for Related Dependencies (Low Token Footprint)
        for primary_file in list(visited_files):
            related = (
                self.index.dependency_graph.get_dependencies(primary_file)
                | self.index.dependency_graph.get_dependents(primary_file)
            )

            for rel_path in related:
                if rel_path in visited_files:
                    continue

                manifest = self.index.manifests.get(rel_path)
                if not manifest:
                    continue

                signatures = []
                for cls in manifest.classes:
                    methods = [f"  def {m.name}(...)" for m in cls.methods]
                    signatures.append(f"class {cls.name}:\n" + "\n".join(methods))
                for fn in manifest.functions:
                    signatures.append(f"def {fn.name}(...)")

                raw_sig_block = "\n".join(signatures)
                if not raw_sig_block.strip():
                    continue

                # Wrap signature blocks to ensure signatures/docstrings don't escape prompt boundaries
                safe_sig_block = wrap_untrusted_context(file_path=rel_path, raw_content=raw_sig_block)
                sig_tokens = self._approximate_tokens(safe_sig_block)

                if budget_remaining - sig_tokens > 200:
                    selected_signatures.append({"path": rel_path, "signatures": safe_sig_block})
                    budget_remaining -= sig_tokens
                    visited_files.add(rel_path)

        estimated_tokens = self.max_token_budget - budget_remaining

        return TargetedContext(
            primary_files=selected_primary_files,
            related_signatures=selected_signatures,
            dependency_graph_summary=dependency_summaries,
            estimated_tokens=estimated_tokens,
        )